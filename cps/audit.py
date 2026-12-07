# -*- coding: utf-8 -*-

#  This file is part of the Calibre-Web (https://github.com/janeczku/calibre-web)
#
#  This program is free software: you can redistribute it and/or modify
#  it under the terms of the GNU General Public License as published by
#  the Free Software Foundation, either version 3 of the License, or
#  (at your option) any later version.

"""审计事件写入（契约见 ../ops/docs/audit-contract-2026-12.md）。

Why 独立于业务日志：日志回答「发生了什么」，审计要回答「谁对什么做了什么」。
magicbook 没有 ES 客户端，事件先落本地 app.db 的 `audit_event` 表（只追加），
再由 filebeat / 后续同步任务汇聚；写失败只告警，绝不阻断登录、下载等主流程。
"""

import json
import uuid
from datetime import datetime, timezone

from flask import has_request_context, request

from . import logger, ub

log = logger.create()

SERVICE = "magicbook"


def _client_ip():
    if not has_request_context():
        return None
    forwarded = request.headers.get("X-Forwarded-For", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.remote_addr


def _current_actor():
    """actor 只从会话里的已登录用户取，不信任请求头。"""
    if not has_request_context():
        return "system", None, None
    from .cw_login import current_user

    # current_user 在无请求上下文/未登录时可能是 None 或匿名代理，两者都不能当已登录
    if getattr(current_user, "is_authenticated", False):
        return "user", str(current_user.id), current_user.name
    return "anonymous", None, None


def write_event(action, target_type=None, target_id=None, result="success", reason=None,
                detail=None, actor_type=None, actor_id=None, actor_name=None):
    """写一条审计事件；任何异常都吞掉并记 ERROR（审计是旁路能力）。

    Why 用独立 session 提交：调用点多在业务事务中间（删书、改用户、改配置），
    复用业务 session 会把未完成的业务事务提前 commit、失败时又会把业务写入
    一起 rollback。ub.audit_session 绑定独立连接，只在自己的短事务里落库。
    """
    try:
        if actor_type is None:
            actor_type, actor_id, actor_name = _current_actor()
        event = ub.AuditEvent(
            event_id=str(uuid.uuid4()),
            occurred_at=datetime.now(timezone.utc).replace(tzinfo=None),
            service=SERVICE,
            actor_type=actor_type,
            actor_id=actor_id,
            actor_name=actor_name,
            action=action,
            target_type=target_type,
            target_id=None if target_id is None else str(target_id),
            result=result,
            reason=None if reason is None else str(reason)[:1000],
            trace_id=logger.trace_id_var.get() or None,
            client_ip=_client_ip(),
            user_agent=((request.headers.get("User-Agent") or "")[:512] or None)
            if has_request_context() else None,
            detail=None if detail is None else json.dumps(detail, ensure_ascii=False),
        )
        session = ub.audit_session or ub.session
        session.add(event)
        session.commit()
    except Exception as ex:  # noqa: BLE001 - 审计失败不得影响业务
        try:
            (ub.audit_session or ub.session).rollback()
        except Exception:  # noqa: BLE001
            pass
        log.error("审计写入失败 action=%s target=%s:%s result=%s: %s",
                  action, target_type, target_id, result, ex)


def write_login(username, success, reason=None, user_id=None):
    """登录成功/失败（匿名主体，用户名来自表单）。"""
    if success:
        write_event("user.login", "user", user_id, "success",
                    actor_type="user", actor_id=None if user_id is None else str(user_id),
                    actor_name=username)
    else:
        write_event("user.login_failed", "user", user_id, "failed", reason,
                    actor_type="anonymous", actor_name=username)
