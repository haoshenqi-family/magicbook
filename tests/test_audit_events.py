# -*- coding: utf-8 -*-

"""审计事件（2026-12）：表结构、登录成功/失败留痕、写失败不阻断业务。

Why 真库 + 真路由：审计的价值在于「事件真的落库且主体/动作正确」，
单测 mock 掉 session 只能证明调用了函数，证明不了字段没写歪。
"""

import json

from cps import audit, ub


def _events(action=None):
    ub.session.expire_all()
    query = ub.session.query(ub.AuditEvent)
    if action:
        query = query.filter(ub.AuditEvent.action == action)
    return query.order_by(ub.AuditEvent.id.desc()).all()


def test_audit_table_is_created_and_append_only(app):
    assert ub.AuditEvent.__tablename__ == "audit_event"
    columns = {column.name for column in ub.AuditEvent.__table__.columns}
    assert {"event_id", "occurred_at", "actor_type", "actor_id", "action",
            "target_type", "target_id", "result", "trace_id", "detail"} <= columns


def test_successful_login_is_audited_with_actor(app):
    client = app.test_client()
    before = len(_events("user.login"))

    resp = client.post("/login", data={"username": "admin", "password": "admin123"})
    assert resp.status_code == 302

    rows = _events("user.login")
    assert len(rows) == before + 1
    event = rows[0]
    assert event.actor_type == "user"
    assert event.actor_name == "admin"
    assert event.result == "success"
    assert event.target_type == "user"
    assert event.service == "magicbook"
    assert event.occurred_at is not None


def test_failed_login_is_audited_without_password(app):
    client = app.test_client()
    before = len(_events("user.login_failed"))

    resp = client.post("/login", data={"username": "admin", "password": "definitely-wrong"})
    assert resp.status_code == 200

    rows = _events("user.login_failed")
    assert len(rows) == before + 1
    event = rows[0]
    assert event.actor_type == "anonymous"
    assert event.actor_name == "admin"
    assert event.result == "failed"
    assert event.reason == "wrong_credentials"
    # 红线：任何形式的明文口令都不许进审计
    assert "definitely-wrong" not in (event.reason or "")
    assert "definitely-wrong" not in (event.detail or "")


def test_detail_is_json_and_sensitive_reason_truncated(app):
    audit.write_event("test.action", "thing", 1, "success", detail={"k": "中文"})
    event = _events("test.action")[0]
    assert json.loads(event.detail) == {"k": "中文"}

    audit.write_event("test.long", "thing", 2, "failed", "x" * 2000)
    event = _events("test.long")[0]
    assert len(event.reason) == 1000


def test_write_failure_does_not_raise(app, monkeypatch):
    class BrokenSession:
        def add(self, _):
            raise RuntimeError("db down")

        def commit(self):
            raise RuntimeError("db down")

        def rollback(self):
            pass

    monkeypatch.setattr(audit.ub, "session", BrokenSession())
    # 审计是旁路：数据库写失败必须被吞掉，不能把登录/下载主流程带崩
    audit.write_event("test.broken", "thing", 3, "success")
