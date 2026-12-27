# AC · R301 Buddy Petdex 标准 8×9 动画皮肤

> 状态：已完成（2026-12-27；用户确认 dev 验收通过，生产 tag `release-20261227-b0af9a5`）
> 对应：[HLD](../hld.md) · [LLD](../lld.md) · moon-well R277

## A. 数据与兼容

- [x] A1 GIVEN moon-well 已上线 R277，WHEN 请求 `/buddy/catalog` 或 `/buddy/mine`，THEN 原有伙伴字段 `code/name/rarity/unlockType/imageUrl/fullImageUrl/owned/equipped/claimable` 名称与语义不变，`dobby/hedwig/harry/hermione` 额外带合法 `sprite`，`robot` 等其余伙伴的 `sprite` 为 `null` 或缺省。
- [x] A2 GIVEN 旧 magicbook 或 MagicLens 读取新增字段，WHEN 未理解 `sprite`，THEN 继续只用 `imageUrl/fullImageUrl`，行为不回归。
- [x] A3 GIVEN 用户已有装备关系，WHEN 本功能部署，THEN `buddy_def` 只增加可空字段，`user_buddy` 无迁移，已拥有/已装备状态不变。

## B. 资源与契约

- [x] B1 GIVEN 4 份 Petdex v1 atlas，WHEN 准入校验，THEN 文件为 PNG/WebP、1536×1872、8×9、每帧 192×208，来源/作者/许可/审核人/SHA-256 可追溯。
- [x] B2 GIVEN 4 份 Petdex 社区资源没有明确再分发授权，WHEN 登记与目录下发，THEN 来源台账只能标为 `internal-testing-only`，UI 仅用于内测，公开或商业使用前必须授权或替换。
- [x] B3 GIVEN 页面加载动画，WHEN 查看浏览器网络，THEN 只请求同源 `/ajax/buddy/catalog` 与 `/ajax/buddy/image?...`，对 `petdex.dev`、`assets.petdex.dev` 及其他第三方域名请求数为 0。
- [x] B4 GIVEN 本功能上线，WHEN 对比 CSP，THEN `default-src/script-src/connect-src/img-src` 未新增任何外部源或通配符。

## C. 悬浮 Buddy

- [x] C1 GIVEN 用户装备 `dobby/hedwig/harry/hermione` 之一且资源有效，WHEN 打开任意登录态页面，THEN 同源 atlas 加载并严格校验尺寸后，FAB 以透明背景播放 `idle`，不再显示圆形静态头图或白底。
- [x] C2 GIVEN FAB 正在播放动画，WHEN 拖拽、吸附、hover 快捷气泡、点击打开对话/邮件、隐藏和唤回，THEN 原有命中区、几何与交互无回归，Canvas 不抢指针事件。
- [x] C3 GIVEN AI 正在生成回复，WHEN 进入思考态，THEN 播放 `review` 循环；WHEN 回复结束或失败收尾，THEN 返回当前基础状态而不把闲置误改成活跃。
- [x] C4 GIVEN 45 秒无操作，WHEN 进入闲置态，THEN 播放 `waiting`；WHEN 鼠标、键盘、点击或触摸恢复活动，THEN 返回 `idle`，思考期间仍以 `review` 为高优先级。
- [x] C5 GIVEN 伙伴可见并收到站内信，WHEN `showLetter()` 触发，THEN `waving` 完整播放 700ms 一次后回到当前持续状态；伙伴隐藏时不播放主体动画，只保留唤回角标。
- [x] C6 GIVEN 聊天请求失败收尾，WHEN 伙伴动画可用，THEN `failed` 完整播放 1220ms 一次后回到当前持续状态；错误提示与现有聊天错误处理不变。

## D. `/buddy` 花名册

- [x] D1 GIVEN 登录用户打开 `/buddy`，WHEN 4 个带 sprite 的伙伴卡片完成资源校验，THEN 卡片显示透明背景 `idle` 动画，名称、稀有度、领取/装备按钮与卡片 id 不变。
- [x] D2 GIVEN `robot` 等其余伙伴无 `sprite`，WHEN 渲染花名册，THEN 它们只显示原静态全身图，不发 atlas 请求。
- [x] D3 GIVEN 用户领取或装备伙伴导致花名册重绘，WHEN 旧动画控制器存在，THEN 先销毁旧 rAF 与回调，再为新卡片建立控制器，不出现重复播放或操作旧 DOM。
- [x] D4 GIVEN 花名册卡片滚出视口，WHEN 无交集，THEN 暂停播放；滚回视口后继续。多个可见卡片不得互相切换同一 Canvas 或共用可变状态。

## E. 降级与边界

- [x] E1 GIVEN moon-well 不返回 `sprite`、返回未知 `format` 或布局值不符，WHEN 页面渲染，THEN 不创建动画循环，只显示现有静态头像。
- [x] E2 GIVEN atlas 返回 404/5xx/超时、解码失败或实际像素尺寸不符，WHEN 加载结束，THEN Canvas 被清空并隐藏，静态头像保持可见，无裂图、空白或控制台未处理异常。
- [x] E3 GIVEN 静态图也加载失败，WHEN 页面初始化，THEN 继续使用现有文字「AI」兜底，不因 sprite 逻辑改变既有兜底。
- [x] E4 GIVEN `prefers-reduced-motion: reduce`，WHEN 页面加载与状态变化，THEN 只绘制当前状态第 0 帧，不启动 rAF 循环；静态降级路径不受影响。
- [x] E5 GIVEN 页面切到后台，WHEN `visibilitychange` 为 hidden，THEN 所有伙伴控制器停止 rAF；恢复为 visible 后只恢复一个循环并重置状态计时。
- [x] E6 GIVEN 本功能执行，WHEN 检查网络与存储，THEN 不写 localStorage/sessionStorage/cookie，不上传用户数据，不访问 Petdex API。
- [x] E7 GIVEN 本功能上线，WHEN 使用 MagicLens、AI 对话、记忆、积分、站内信与快捷动作，THEN 行为与验收前一致；本阶段不支持 Petdex v2 8×11。

## F. 自动化与上线

- [x] F1 新增的 Petdex v1 常量、状态映射、降级、暂停、同源与 CSP 守卫测试全绿。
- [x] F2 `node --check` 对 `buddy-sprite.js`、`ai_chat.js`、`buddy.js` 通过。
- [x] F3 现有 Buddy、FAB 动画、邮件、快捷动作、CSP、阅读器回归测试全绿。
- [x] F4 ops 集成套件登录态用例断言 4 个 sprite 元数据、静态伙伴回落与同源 atlas 200/Content-Type，`guard.py` 无缺口。
- [x] F5 dev 真机验证登录/匿名页、移动端、EPUB/PDF/TXT、后台切回、减少动效和资源 404 降级。
- [x] F6 L1/L2/L3、需求基线、两仓 LLD 状态行与台账状态已按交付情况回填。

> 2026-12-27 用户确认 dev 验收通过；本轮自动化与无头浏览器重点复验花名册 4 张 Canvas、同源图片代理和加载超时，FAB 与跨页面人工矩阵采用用户验收结论。
