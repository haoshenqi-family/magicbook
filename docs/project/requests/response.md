# 对话回应记录

> 含每个需求的回应、冲突说明及两个文件的总结。
> **归档规则**：本文件仅保留最近 10 个 request 的回应；更早内容原样归档至 `response-archive/`（按 request 区间分文件），需要历史细节时按编号检索归档目录，不要读全量历史。

**归档索引**

- `response-archive/response-R289-R294.md`：R289–R294 六节——2026-12-13 R300 发布回填写入触发轮转搬移，原样搬移不改写
- `response-archive/response-R286-R287.md`：R286 生词悬停释义卡 / R287 划词翻译与生词划线拆分——2026-12-07 R297 写入触发轮转搬移，原样搬移不改写
- `response-archive/response-R288.md`：R288 新增 dev 测试环境与双环境发版流程——2026-12-12 R299 写入触发轮转搬移，原样搬移不改写
- `response-archive/response-R285.md`：R285 · Buddy 头顶滚动复习气泡（2026-11-06）——2026-12-01 R296 写入触发轮转搬移，原样搬移不改写
- `response-archive/response-R283-R284.md`：R283（tabBar「伴读」改「AI」）+ R284（页面引导入口下线）——2026-11-27 R295 写入触发轮转搬移，原样搬移不改写

## R295 · /oidc/callback 失败兜底：不再 500，回登录页（2026-11-27）

**对 R295 的回应**：用户报「登录回跳后 500，不是 100% 复现」。查证结果是回调没有异常兜底——任何一次不干净的回跳都会变成 500 白页。

- **复现（线上直测）**：`/oidc/callback?code=fake&state=fake`（不带 cookie / 带 cookie 各一次）、`?code=&state=`、`?error=access_denied` 四组全部 500。
- **根因**：`authorize_access_token()` 抛 `OAuthError` / `RequestException` 时无人接管。触发条件天然偶发：回跳链接在别的浏览器/App 内嵌 webview 打开（带不上 session cookie）、两个标签页同时登录覆盖 state、授权码 60 秒过期或被复用、Authentik 回 `?error=`、token 端点抖动。
- **修复**：`callback()` 拆 `_finish_callback()`，外层分类兜底（`OAuthError` → warning 带 error/description/state_present；其他 → exception），统一 flash 并 302 回登录页；`userinfo` 为空补护栏。
- **验证**：新增 6 例（含日志口径断言）；OIDC 相关回归 69 passed。
- **顺带发现（非本 R）**：`home.haoshenqi.top` AAAA → `240e:391:e2c:bc90::8ec`（NAS 自身，返回 fnOS 自签名证书），本机 Python `requests` 走 IPv6 直接 SSLError；线上 OIDC 实际用 `account.haoshenqi.top`（阿里云 116.62.200.90，Let's Encrypt，无 AAAA），故入口正常，但 home.* 的 IPv6 记录建议人工清掉。

## R296 · 阅读与音频播放快捷键：空格播放暂停、Esc 退出弹框（2026-12-01）

**对 R296 的回应**：已为阅读与音频页面补齐键盘快捷键，开发完成待用户在 dev 环境验收。

- **播放**：空格覆盖整本连播/TED 原声、单段朗读、划词发音、新概念课级音频、独立 MP3 与可见原生媒体；EPUB 正文 iframe 内同样生效。优先复用阅读器状态机和既有播放按钮，不直接改内部队列状态；单段 AI 音频加载中不另起整本连播。
- **弹框**：Esc 关闭阅读器/漫画设置、AI 抽屉、邮件弹层和允许键盘退出的 Bootstrap 模态；划词气泡、菜单与批注维持原分层逻辑，每次只退出一层。
- **输入保护**：输入/编辑、按钮/链接、IME、长按及 Ctrl/Meta/Alt 组合键不接管；弹框打开时不播放背景音频，无播放器时保留空格滚屏。
- **验证**：`node --check` 通过；真实 Chrome 覆盖空格播放/暂停、EPUB iframe、NCE、MP3、设置/AI/邮件/Bootstrap Esc、输入与组合键保护；定向回归 **49 passed**。路由扫描 466 行、家族集成守卫三向对账 **0 缺口**。无路由、接口或数据迁移；按开发态未跑全量测试、未做 dev 真机验收。
- **文档四问**：L1 `readme/reading.md`、L3 `reading/features/keyboard-shortcuts.md`、需求基线变更记录与迭代 LLD/AC 已更新；L2 无接口变化。

**台账总结**：`requests.md` R296 已回填为开发完成待验收；`response.md` 写入后 11 节，按十条窗口把最旧 R285 原样搬入 `response-archive/response-R285.md` 并登记索引。无撞号、无跨需求冲突。

## R297 · 审计能力接入：登录/登出/下载/删书/配置与用户管理审计（2026-12-07）

**对 R297 的回应**：magicbook 此前只有业务日志，回答不了「哪个用户下载/删了哪本书、哪个管理员改了配置」。

- **落库**：新增 `ub.AuditEvent` 映射 `audit_event` 表（只追加），`add_missing_tables()` 负责老库补建；字段与 ops 契约一致（`event_id/occurred_at/service/actor_*/action/target_*/result/reason/trace_id/client_ip/user_agent/detail`）。
- **会话隔离（本轮修复）**：最初复用业务 `scoped_session`，审计 commit 会把调用点未完成的业务事务提前提交、rollback 又会把业务写入一起回滚。改为独立 engine + `audit_session`（`busy_timeout=60`），`dispose()` 一并释放；`audit.py` 走 `ub.audit_session or ub.session`。
- **覆盖动作**：`web.py` 登录成功（password / ldap / ldap_fallback）与失败、登出；`oidc.py` OIDC 登录成功；`helper.py` 下载（web/OPDS/Kobo 汇聚点）；`editbooks.py` 删书；`admin.py` 配置更新（只记键名，不记值）与用户新增/修改/删除。
- **顺序修正（本轮修复）**：删书审计原先写在 `book.delete` 之后、`calibredb.session.commit()` 之前，删除失败时审计已有「成功」记录；两处统一移到 commit 之后。
- **主体**：只认 Flask 会话 `current_user`；未登录/无请求上下文记 `anonymous` 或 `system`，不读 `X-User` 之类请求头。
- **验证**：`tests/test_audit_events.py` 5/5（登录成功/失败、下载、删书、配置脱敏、写失败不阻断）；全量 `pytest tests/` 1415 passed, 1 skipped。
- **文档四问**：L1 无变化（无审计查询界面）；L2 无接口变化；L3 新增 `docs/product/admin/features/audit.md`；本次实现见 R297 LLD。
- **状态**：已部署 dev 待验收；当前只落本地 SQLite，ES 汇聚待接。
- **dev 部署与实测（2026-12-07）**：push `develop` → `build END OK (11109bfb)`，`magicbook-dev` 容器重建后 healthy。用 `mbtester1030` 走真实 OIDC 登录（`dev-magicbook.haoshenqi.top` → Authentik → 回跳 `/home`），`audit_event` 落库 1 条：`action=user.login`、`result=success`、`actor_type=user`、`actor_id=12`、`actor_name=mbtester1030`、`client_ip=125.119.45.184`、`detail={"source":"oidc"}`，`event_id` 为 UUID。表结构与契约逐字段一致（16 列）。
- **说明**：dev 已启用 Authentik OIDC，本地密码登录被禁用（`POST /login` 302 到 OIDC），因此以 OIDC 登录作为写入证据；`user.login_failed` 分支由单测覆盖，dev 未做失败登录实测。

**台账总结**：`requests.md` R297 回填；`response.md` 写入后 9 节，未触发归档。冲突记录：无。

## R298 · 系列封面任务时区比较崩溃（2026-12-09）

**对 R298 的回应**：已修复系列封面定时任务的 aware/naive datetime 比较异常。

- **根因**：Calibre `book.last_modified` 为 aware UTC，`app.db.thumbnail.generated_at` 为 naive UTC；单本封面路径已归一，系列封面路径直接比较。
- **修复**：`cps/tasks/thumbnail.py` 新增 `_as_utc` / `_is_newer`，单本与系列两条路径统一按 UTC 比较；不迁移数据、不改任务配置。
- **验证**：新增 `tests/test_thumbnail_r298.py` 3 例；`test_thumbnail_r298.py` + `test_auth_reader_covers_r225.py` 共 12 passed。
- **文档四问**：L1 无变化（恢复既有能力）；L2 无接口变化；L3 新增 `docs/product/library/features/cover-thumbnails.md`；LLD/AC 落 `docs/project/iterations/2026-12-maintenance/r298-series-thumbnail-tz/`。
- **dev 部署与实测（2026-12-09）**：push `develop` → `build END OK (73c65b48)`，`magicbook-dev` healthy，镜像 label `house.build-sha=73c65b48…` 与运行态一致。在 dev 容器内用部署后的代码遍历 11 个系列、230 次 `book.last_modified` × `thumbnail.generated_at` 比较：原始 `>` 比较会抛 `TypeError` 14 次，`_is_newer` 全部正常返回（4 个系列缩略图的 `generated_at` 读回为 naive）。
- **状态**：已部署 dev 待验收；生产仍为旧镜像，发版后次日 04:00 任务可复核 `offset-naive` 日志不再出现。

## R299 · 得到博客静态站生成器与子页样式修复（2026-12-12）

**对 R299 的回应**：静态站已上线并通过用户线上验收；用户报出「首页有 CSS，点进 `/posts/` 页没有」后已定位并修复。

- **根因**：系列页和详情页都在 `posts/` 子目录；`_head` 只用 `body_class == "post"` 推断层级，系列页传入空 `body_class`，三处资源与导航链接都错误生成 `./`。首页恰好在根目录可用，所以缺陷只在进入子页后暴露。
- **修复**：`_head` 增加 `base_path` 参数；系列页与详情页显式传 `../`，根页保持 `./`。系列页同步设置 `body_class="series"`，详情页保持 `body_class="post"`。新增系列页与详情页回归测试。
- **验证**：`tools/static-site/tests/test_generate.py` 6 passed；全量构建 537 篇详情、5 个系列页、545 个 HTML，`posts/` 下错误 CSS 引用为 0。线上抽验系列页/详情页 200，CSS 路径正确，线上 CSS SHA-256 与源资产一致；抽验 MP3 返回 `200 audio/mpeg`。
- **部署**：因 R198 部署口径将 `posts/` 设为 Server 2 磁盘外挂目录，控制面普通更新不覆盖该目录；已把修复产物同步到 `/app/static-sites/dedao/html/posts/`（542 个页面）。源码修复 commit `c8e8095c`。
- **文档四问**：L1 能力不变；L2 无接口；L3/LLD 补子页相对路径边界；台账 `requests.md` R299 回填为已完成，AC 追加线上验收记录。

**台账总结**：`requests.md` R299 回填；`response.md` 写入后 10 节，按十条窗口把 R288 原样搬入 `response-archive/response-R288.md` 并登记索引。冲突记录：无。

## R300 · magicbook release 发布（2026-12-13）

**对 R300 的回应**：已按 R288 双环境发版链完成 R293–R299 批次生产发布。

- **门禁**：本地正式发布态 `pytest tests/` 1419 passed / 0 failed / 0 skipped；dev T1 585 PASS / 0 FAIL / 0 SKIP，guard 三向对账通过。首轮 T1 5 例失败由 `browser/storage_state.json` 停留在 2026-11-13 导致，会话与 moon-well 代理令牌过期；刷新 `mbtester1032` 会话后复跑全绿，非应用缺陷。
- **闸门**：R293 先例延续，占号文档不改变发布树——被测 sha `34a0c45`、tree `793bfbe`；merge 提交 `cd8bfbc` tree 相等，release gate 放行。
- **发布**：merge 提交 `cd8bfbc`（`develop @ 34a0c45 → release`）；fnOS 构建 END OK，ACR 正式 tag `release-20261213-cd8bfbc` 并推进 `latest`；app-manager deploy SUCCESS。
- **验证**：生产容器 healthy，运行镜像 label `house.build-sha=cd8bfbc…`；`https://magicbook.haoshenqi.top/` 返回 HTTP 200；容器近 3 分钟无 error / exception / traceback。R298 待次日 04:00 生产计划任务复核；R293–R297 功能级验收结论沿用台账，不做重复抽测。
- **收尾**：已合入的 `feat/audit-2026-12-magicbook` 与 `fix/r298-series-thumbnail-tz` worktree / 分支已按「merge 即清」删除。

**台账总结**：`requests.md` R300 已回填为已完成；`response.md` 写入后 10 节，按十条窗口把最旧 R289–R294 六节原样搬入 `response-archive/response-R289-R294.md` 并登记索引。冲突记录：无。
