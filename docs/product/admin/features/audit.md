# 审计事件（L3）

> 读者：要新增审计埋点或排查审计缺口的人。
> 事件模型与保留期见 [ops 审计契约](../../../../ops/docs/audit-contract-2026-12.md)，
> 本次实现见 [R297 LLD](../../../project/iterations/2026-12-audit/r297-audit/lld.md)。

## 1. 模块落位

| 位置 | 职责 |
| --- | --- |
| `cps/audit.py` | 唯一写入口：actor 解析、IP/UA 提取、截断、异常吞掉 |
| `cps/ub.py` `AuditEvent` | `audit_event` 表模型，字段与 ES 契约对齐 |
| `cps/ub.py` `audit_session` | 审计专用独立 session（独立连接，60s busy_timeout） |
| `cps/ub.py` `add_missing_tables` | 存量库补建审计表 |

## 2. 写入路径

1. 业务代码调用 `audit.write_event(action, target_type, target_id, result, reason, detail)`。
2. 未显式给 actor 时取 Flask 会话里的 `current_user`：已登录记 `user`，否则 `anonymous`，
   无请求上下文记 `system`。
3. `occurred_at` 用 UTC；`trace_id` 取日志上下文；`client_ip` 取 `X-Forwarded-For` 首项。
4. 写入 `ub.audit_session` 并提交；异常 rollback 自己并打 `ERROR`，不向调用方抛出。

## 3. 边界条件

- **禁止复用 `ub.session`**：审计 commit 会把调用点未完成的业务事务提前提交，
  rollback 会把业务写入一起回滚。
- 审计必须在业务提交**之后**记录 success；先记后提交会产生假证据。
- 密码、token、cookie、完整凭证禁止进 `reason`/`detail`；配置只记键名。
- `reason` 截断到 1000，`user_agent` 截断到 512，`detail` 统一 `json.dumps(ensure_ascii=False)`。
- `target_id` 统一转字符串，避免整数/字符串混存导致查询漏命中。
- 匿名用户下载：`current_user` 不是已登录用户时 actor 为 `anonymous`，但仍记录下载事实。

## 4. 查询

```sql
SELECT occurred_at, action, target_type, target_id, result
FROM audit_event WHERE actor_id = '21' ORDER BY occurred_at DESC LIMIT 50;

SELECT * FROM audit_event WHERE target_type = 'book' AND target_id = '147';
```

## 5. 排查清单

| 现象 | 先查 |
| --- | --- |
| 表不存在 | 启动日志 `add_missing_tables` 是否执行；库文件权限 |
| 事件缺失 | 日志搜「审计写入失败」；SQLite 是否 `database is locked` |
| actor 为空 | 是否在登录成功前写事件；OIDC 回调是否已 `login_user` |
| 业务事务被提前提交 | 是否误用了 `ub.session` 而不是 `ub.audit_session` |
