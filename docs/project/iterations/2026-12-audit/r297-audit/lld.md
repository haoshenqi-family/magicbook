# R297 审计能力接入 LLD

状态：开发完成待验收（定向与回归测试通过，未部署 dev）

## 背景

magicbook 的 `app.db` 没有可信的「谁做了什么」记录：`downloads` 只有 book_id/user_id，
`user` 表没有时间字段，登录/删书/改配置只能翻文本日志。家族审计契约要求独立证据行，
因此新增本地 `audit_event` 表先落库，后续由 filebeat / 同步任务汇聚到 ES。

## 范围

| 动作 | 调用点 | 说明 |
| --- | --- | --- |
| `user.login` | `web.handle_login_user`、`oidc.callback` | 密码、LDAP、LDAP 回退、OIDC 四条成功路径 |
| `user.login_failed` | `web.login` | 只记 `wrong_credentials`，不记密码 |
| `user.logout` | `web.logout` | 清会话前写，否则取不到 `current_user` |
| `book.download` | `helper.get_download_link` | web / OPDS / Kobo 三条入口的汇聚点 |
| `book.delete` | `editbooks` 两个删除函数 | 业务事务提交后写，避免假证据 |
| `config.update` | `admin.configuration` | 只记改了哪些键，不记值 |
| `user.create/update/delete` | `admin` | 含角色变更（`role` 进 detail） |

## 关键决策

| 决策 | 理由 |
| --- | --- |
| 先落本地 `audit_event` 表 | magicbook 没有 ES 客户端；本地表可按 actor/target/action 查询，且失败不影响业务 |
| 字段与 ES 契约逐字对齐 | 同步任务直接把行转 JSON 推 ES，无需二次映射；`detail` 存 JSON 文本 |
| 独立 `ub.audit_session` | 复用业务 session 会在删书/改用户事务中途 commit 或 rollback，破坏业务原子性 |
| 审计写失败只 `ERROR` | 登录、下载不能因为审计库锁而失败；缺口靠日志反查 |
| 删书审计移到 `commit()` 之后 | 先记 success 再提交，失败时会留下「审计说有、库里没有」的假证据 |
| actor 只取 `current_user` | 请求头可伪造；匿名/系统任务分别记 `anonymous` / `system` |

## 数据与迁移

- 新表 `audit_event`：`event_id` 唯一、`occurred_at` 非空、`service/actor_type/action/result` 非空，
  `reason` 1000、`user_agent` 512、`detail` 文本。
- 存量库：`ub.add_missing_tables()` 显式 `CREATE TABLE`（`create_all` 不会给已存在的库补新表）。
- 新库：`init_db` 的 `create_all` 自动带出，两条路径都幂等。

## 交付四问

- **L1 用户可见能力**：无变化（暂无审计查询界面）。
- **L2 契约**：无新增接口；事件模型引用 ops 契约。
- **L3 实现/边界**：新增 `docs/product/admin/features/audit.md`。
- **本次实现**：本 LLD。

## 验证

```bash
/path/to/magicbook/.venv/bin/python -m pytest tests/test_audit_events.py -q
```

- 审计专项 5/5：表结构、登录成功 actor、登录失败不含明文口令、detail JSON 与截断、
  写失败不抛出。
- 回归：全量 61 passed；OIDC 相关 50 passed。

## 边界与遗留

- **未自动推送 ES**：本地表是事实源，汇聚链路（filebeat / 同步任务）尚未落地。
- 下载审计在 `get_download_link` 生成链接时记录；真正传输中断无法感知，属已知边界。
- 配置审计只记键名，无法回答「从什么改成什么」；如后续需要变更前后值，须先做敏感值脱敏设计。
- 上传、编辑元数据、书库扫描暂未接入，按契约 §4 属后续补齐项。
