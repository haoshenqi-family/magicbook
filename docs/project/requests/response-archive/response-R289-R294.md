# response-archive R289–R294

> 搬移触发：2026-12-13 R300 发布回填写入后，`response.md` 超出最近 10 节窗口；按规则把最旧 R289–R294 批次原样搬移至此，不改写原文。原 `response.md` 自 R293 起缺回应节，属历史窗口欠账；本轮在归档补占位，不改写历史内容。

## R289 · 滚动复习正文升级为单词详情分页轮播（2026-11-08）

**对 R289 的回应**：用户原话「滚动复习的功能，改为显示单词详情。但是每次只显示一部分，
每次显示不超过3行」；两问拍板——只用**已缓存详解**（零计费），每词展示「基本意思 +
一个随机模块」避免太长，同词连翻多页。

- **数据面**：新增薄代理 `POST /ajax/vocabulary/detail-cached-batch`（`routes/vocab.py`，
  `@user_login_required`）→ moon-well R248 `POST /vocabulary/detail/cached-batch`
  （只读缓存批量端点，miss 不出现在结果里、绝不触发生成）。词表归一（trim/弯撇号/
  小写/去重/`_READING_WORD_RE` 白名单）、上限 50 与上游同口径；空/全非法词表本地短路
  不打上游。**逐词详解代理 `/ajax/reading-word-detail` 仍是禁区**（miss 即计费），
  R285 守卫测试把两条计费路径一起钉死。
- **前端分页**：`ai_chat.js` R285 块内新增页装配（基本意思前 2 义项 + 随机模块 ≤2 页、
  每词 ≤4 页）与 `review.pages/page` 状态；tick 先在词内翻页、翻完换词；词源按句切页
  （~60 字/页）；`.ai-review-detail` 用 `-webkit-line-clamp: 3` 硬钳 3 行。
  无缓存词与详情接口失败一律回退 R285 简卡（增强层语义，可观测性在代理日志）。
- **i18n**：新增 4 词条（Collocations/Word forms/Slang/Fun facts）走种子+PO+MO
  三方并 `pybabel compile -f`；Etymology/Synonyms/Antonyms 复用存量。
- **验证**：定向 `test_r285_rolling_review(13) + test_r289_detail_cached_batch_proxy(8)
  + test_i18n_seed_contract + test_vocab_test_proxy` 共 **52 passed**；相关面回归
  （R280 伴读/R244 动画/R227 语音/公共解包/learning 代理/CSP/词详解批量）**155 passed**；
  `node --check` 与 `pybabel` 通过。守卫测试新增 R289 分页专项
  （翻页优先于换词/页数上限/3 行钳制/失败回退）。
- **文档四问**：L1 `readme/companion.md` 滚动复习段改写；L2 `companion/interface.md`
  端点表 +1 行与口径；L3 `companion/features/rolling-review.md` 增 R289 节与降级行；
  需求基线 §6.1 + 变更记录；LLD 落 `iterations/2026-11-rolling-review/r289-detail-pages/`。
**驻留登记**：worktree `../magicbook-r289-review-detail-pages`，分支 `feat/r289-review-detail-pages`，
基线 `7b748bc0`（含占号提交），merge 后保留待验收；验收通过后 `worktree remove` → `branch -d`。
**台账总结**：`requests.md` 第 289 条已回填；`response.md` 本次追加 1 节并轮转搬移最旧 1 节
（R278 → `response-archive/response-R278.md`），窗口恢复 10 节。

## R290 · 小程序每日复习页空题面死卡（2026-11-08）

**对 R290 的回应**：用户截图报障「修复这个小程序的bug」——「每日复习」第 1/20 张只有一行
「看下面的提示，回想这个词」+「揭示答案」，没有任何可回想的内容。

- **复现**：小程序不在容器里跑、本机也没有微信开发者工具，所以复现走真代码渲染——
  `before` 取 `origin/develop`(`38dfb494`) 整棵 `miniprogram/`，用 `miniprogram-simulate`
  （微信官方 `wcc` 模板编译器 + `j-component`）编译**仓库里的 WXML**，再用 `driver.js`
  加载**真实的 `review.js`**（替换 `wx`/`Page` 运行时）跑 `showCard`，把 `setData` 后的 data
  交给模板，套真 `app.wxss`+`review.wxss` 无头 Chrome 截图。**渲染结果与用户截图同形**：
  一句灰字提示语，没有题干。
- **根因（两层）**：① `review.wxml` 把题干只挂在 `mode === 'CHOOSE' || mode === 'SPELL'`
  两个分支上，而 `review.js#pickMode` 只对这两种题型返回具体值，`RECALL`
  （后端自适应与 legacy 梯度最常用的档位）被降成 `SELF` 落进 `wx:else` 的提示语——
  后端下发的 `meaning` 就在手里，前端从未渲染它；② `SELF` 分支也不亮词面（词面只在
  `revealed` 后出现），所以释义缺失（详解缓存未命中 `meaning=null`）时提示语、释义、词面
  三者全无，卡片是白板。`contextClozeSentence` 同样从未被当题干用过。
- **改法**：呈现态判定抽成纯函数 `utils/review-card.js#presentCard`（与网页端
  `learning-review.js` 同口径）：四选一需释义 + ≥2 选项、拼写需释义、语境完形用挖空句、
  **其余有释义的一律「回忆」且释义即题干**、都没有才退到「自评」（直接亮词面）。
  WXML 改为渲染统一 `stem`（`stemCloze` 决定挖空样式），词面与语境按「已揭示 or SELF」显隐，
  「揭示答案」对回忆与拼写都给（拼写卡不能把人卡在输入框上）。
- **边界**：不补生成释义（只读缓存、不烧积分）、不改后端题型策略、作答回传的
  `questionType` 仍是后端原值（调度口径不变，R271 定下的边界）。
- **验证**：新增 `tests/test_r290_review_card_stem.py` 4 例——Node 跑 `presentCard` 的
  11 组输入矩阵（含释义缺失 / 选项不足 / 未知题型 / 空白释义）、断言「任何队列项必须露出
  题干或词面之一」、WXML 与页面静态锁；小程序静态锁全绿 **58 passed**
  （R271–R283 合计 54 + 本轮 4）；`node --check` 与全部 `.json` 解析通过。
- **视觉证据**（`iterations/2026-11-wx-review-card/r290-review-card-stem/evidence/`）：
  `user-report.jpg`（用户原始截图）、`before-after-recall.png`（回忆卡：左只有提示语 / 右释义即题干）、
  `before-after-no-meaning.png`（缺释义：左空白 / 右亮词面自评）、
  `before-after-recall-revealed.png`（揭示后两边都亮词面与语境）、
  `before-after-choose.png`（四选一无回归）。基线 `develop@38dfb494`，改动为本轮工作区。
- **未做**：**未真机、未在微信开发者工具编译**（本机没有该工具，与 R271–R283 同）；
  证据来自官方模板编译产物 + 真 WXSS，与真机差异只在系统字体与安全区。
- **文档四问**：L1 `readme/miniprogram.md` 复习段补题干来源与缺释义口径；L2 无接口变化；
  L3 新建 `product/miniprogram/features/review.md`；需求基线新增 §R290；
  LLD `iterations/2026-11-wx-review-card/r290-review-card-stem/lld.md`。
- **冲突记录**：本轮占号 `R290` 时 develop 无并行占号；开工后无其他会话改动
  `miniprogram/pages/review/*`，无冲突。
- **状态**：**开发完成待验收**（分支 `agent/fix-miniprogram-review-bug-36fb2af0b54b`，
  PR 见本轮 push 后的 GitHub 链接；小程序需重新上传体验版才能在真机看到修复）。

## R291 · 整页翻译按序逐段渲染与排版修复（2026-11-11）

- **需求**：用户报障「点右上角『译』排版会有问题」，要求在 dev 环境实测；实测确认后用户拍板
  「从当前页面第一段开始，一段一段翻译，直到当前页面的段落都翻译完」，明确不要二路并发。
- **实测复现**（`dev-magicbook.haoshenqi.top/read/487/epub`，`mbtester1030`，DOM 度量为准）：
  ① 可见性判据拿整章宽 iframe 的 `innerWidth`（实测 2310px，视口 462px）恒真，全章 25 段全进
  队列、20 段封顶截断章尾，按钮转圈约 90s；② 19 段译文一次性插入，`scrollWidth` 2291→3215，
  页边界整体后移、正在读的段落被挤走；③ 译文被页边界切成两截（`getClientRects()` 分裂为本页底
  628–739 + 下页顶 20–64）；④ 译文约 5s 自动消失（`per100` 默认 5 兼最小显示秒数）再触发整章回弹；
  ⑤ 关开关第三次重排（3677→2291）。
- **根因**：epub.js default manager 把整章多栏排进一个 iframe，`isElementVisible` 拿 `win.innerWidth`
  当视口恒真；译文块无 `break-inside:avoid`；整页开关复用了段落级 5s 自动隐藏。
- **改法**（用户拍板，取代 R226 的「全部返回后一次渲染」渲染决策）：可见性改按外层
  `.epub-container` 裁切区间求交（`visibleSliceFor`，transform/scrollLeft 两种翻页机制同形）+
  点击瞬间快照当前页；**严格按序逐段**——`step()` 链一段落位再发起下一段，结果到达即插入，
  落位前查 `isConnected`（换章脱附只写缓存不插 DOM，顺带修了旧路径脱附 TypeError）；整页译文
  常驻（`persist`/`_noHide`），关开关才移除，段落级按钮维持 5s 计时；译文块
  `break-inside:avoid;-webkit-column-break-inside:avoid`。缓存每次落位重读重写（避免与划词气泡
  写缓存互相覆盖）。
- **验证轮补丁（自测抓出的自引 bug）**：缓存命中边扫边插会把后面的段落推进当前页区间——
  末页一次点出 13 段（应 4 段）。改两段式：扫描期零插入，缓存命中与 `rendered` 回填均先收集
  后落位、且限定当前页（回填不再整章）。
- **验证**（dev 真机，补丁上线后）：首页点「译」仅落当前页 6 段（0–5），其余 19 段未动；末页
  （缓存空、服务端也无命中延迟）点「译」仅落 21–24 段，performance 时间线 4 个请求**严格串行**
  （每请求 start ≥ 前一请求 end，120–282ms，服务端缓存命中），零跨栏断裂（fragments=0），
  `scrollWidth` 2291→2753（仅 +一列）；译文 28s+ 常驻不消失，关开关全清；再开走缓存命中路径
  仍只落当前页 4 段；段落级按钮译文 2s 时在、8s 后消失（5s 计时回归不变）。静态守卫 43 passed
  （R291 新增 5 例、R226 收缩后 3 例、R215/R183 模块面/R263/R287 既有锁），`node --check` 通过，
  集成套件 `scan_magicbook_routes.py` 无新路由、`guard.py` 三向对账全绿（magicbook 466 行缺口 0）。
- **边界**：不随翻页自动触发请求（R226 保留，回填只读缓存）；「整本译」、划词气泡、段落朗读不动；
  `reading-translate-batch` 契约不变（L2 无变化）；单段 10–18s 的网关时延不在本次范围（服务端有
  缓存时显著变快）；`rendered` 回填若初始定位未 settle 可能落到首页——错过不破坏排版，重开开关即正确。
- **文档四问**：L1 `readme/reading.md` 段落翻译/整页翻译两条改「按序逐段显示 + 常驻」；L2 无接口
  变化；L3 无既有实现文档，实现口径以本轮 LLD 为准；需求基线新增 §R291；
  LLD `iterations/2026-11-page-translate-sequential/r291-page-translate-sequential/lld.md`。
- **冲突记录**：本轮占号 R291 时 develop 无并行占号；r289 worktree 为并行会话验收期驻留，
  与本次改动文件无交集。
- **状态**：**开发完成待验收**（分支 `fix/r291-page-translate-sequential`，merge `develop`
  @ `bcd3f5b7`，dev 环境已部署并真机验证通过；worktree `../magicbook-r291-page-translate-sequential`
  驻留等验收，通过后删）。

**台账总结**：`requests.md` 第 291 条已回填；`response.md` 写入前窗口已有 9 节，
本次新增 R291 后共 10 节，未超窗口、无需归档。

## R292 · 小程序移除 AI 伴读能力（微信上架合规）（2026-11-11）

- **需求**：用户原话「移除小程序的AI能力，否则无法上架」。
- **范围判定**：小程序里的 AI 能力只有一处——R280 接入、R283 改名的「AI」tab（通用对话）。
  复习 / 词汇量测试 / 学习数据 / 账号都不调用模型（复习卡释义只读详解缓存，缺了亮词面，不触发生成）。
- **取「删除」而非「藏入口」**：审核面对的是上传的代码包。只摘 tab、留着对话页与流式通道，
  包里仍有一整套 AI 对话实现，过不过取决于审核扫没扫到；留着也没有用户价值。
  恢复成本低——`git show 5a49872f:miniprogram/` 可取回。
- **改法**：删 `pages/chat/` 整目录；`app.json` 去页面注册与 tabBar 项（底栏变「复习 / 词汇量 / 我」）；
  `utils/api.js` 删 `decodeUtf8` / `parseSseBlock` / `chatStream` 及导出（432 → 241 行）；
  `config.js` 删 `chatTimeout`；登录页副标题与 `project.config.json` 描述去「AI 伴读」；
  `sitemap.json` 的模板残留文案顺手改掉；`miniprogram/README.md` 删 AI 章节并交代原因。
- **不动**：moon-well `/ai/agent/chat`、`scene=general` 分支与 `agent-chat-system-general` prompt
  （接口由网页端与扩展共用）；服务端已有会话历史；网页端与 magiclens 的 AI 伴读。
- **验证**：新增 `tests/test_r292_miniprogram_remove_ai.py` 7 例——其中一条遍历代码包全部
  `.js/.json/.wxml/.wxss`，断言不含 `\bAI\b` / 伴读 / `/ai/` / `agent-chat` 等字样；
  删除 `test_r280_ai_chat.py`、`test_r283_tab_ai.py`（断言全以对话页存在为前提，R280 里仍成立的
  两条生词本锁迁入 R292 文件）；改 `test_r275_home_profile.py`、`test_r282_requrl.py` 各一处。
  小程序相关 12 个测试文件 **57 passed**；全部 `.js` 过 `node --check`、`.json` 过 `JSON.parse`。
  开发态部分单测，未跑全量（不涉及 `cps/`）。集成套件不覆盖小程序，无矩阵行变化。
- **未验证**：**没有用微信开发者工具编译，没有真机运行，没有上传新代码包**。静态锁保证不了
  WXML 渲染与三项底栏的实际观感。
- **仓外待办（需用户）**：① 开发者工具编译确认 → 上传高于 `1.0.1` 的版本 → 提审；
  ② 小程序后台的名称 / 简介 / 服务类目 / 审核备注里若有 AI 描述需手动改，代码仓管不到。
- **文档四问**：L1 `readme/miniprogram.md` 去 AI 伴读并说明移除、索引两行同步；L2 `miniprogram/interface.md`
  改写为现行端点清单（原 SSE 契约指向 git 历史）；L3 `features/ai-chat.md` 顶部加「已下线」横幅、
  正文只读保留，`features/review.md` 一处章节号随 L2 改写更正；需求基线新增 §R292、
  R280 / R283 标注被取代；LLD `iterations/2026-11-wx-remove-ai/r292-miniprogram-remove-ai/lld.md`。
- **冲突记录**：R292 取代 R280 的 AI 伴读部分与 R283 全部（两条历史原文保留，只加标注）。
  占号时 develop 无并行占号；r289 / r291 worktree 为并行会话验收期驻留，与本次改动文件无交集。
- **PingCode**：MB-245（`z6rxRK6G`），In progress（含待验收）。
- **状态**：**开发完成待验收**（分支 `feat/r292-miniprogram-remove-ai`，worktree
  `../magicbook-r292-miniprogram-remove-ai` 驻留等验收，通过后删）。

**台账总结**：`requests.md` 第 292 条已回填；`response.md` 写入前窗口实有 11 节，
加上本次 R292 共 12 节，把最旧两节 R279、R282 原样搬入 `response-archive/` 并登记索引，压回 10 节。

## R293 · 历史回应欠账占位

原 `response.md` 无 R293 回应节；完整需求与发布记录见 `requests.md` 第 293 条。本占位仅维护归档窗口完整性，不补写历史回应内容。

## 2026-11-15（R294：buddy 快捷动作切 moon-well 薄代理+存量懒迁移+配置面扩展三项）

**对 R294 的回应**：用户拍板「两颗球同一份配置」——buddy 页成为扩展悬浮球与宿主球的唯一
配置面。真值源切换 + 懒迁移 + 离线兜底三层落位。

- **交付（cps/routes/buddy.py + buddy.js + ai_chat.js + po/mo）**：
  - GET/POST 切 `_moonwell_proxy("/buddy/quick-actions[ /save]")`；client 回包是
    `response.text`，`_quick_actions_json` 统一解 JSON（非 JSON 按 None 走兜底）。
  - **存量懒迁移**：moon-well `stored=False` 且 view_settings 有真实存量 → 代用户回填一次
    （幂等、每用户首次访问自愈；恰好存过默认四项也算保存行为照迁）。
  - **离线兜底**：moon-well 不可用/未登录 GET 退本地 view_settings（R234 归一语义），
    POST 502 透真实原因；POST 成功后本地 view_settings 同步覆写为热兜底。
  - 配置面 available 7→10（+生词高亮/整页翻译/回顾词卡，po 三 msgid + pybabel 编译）；
    chips 带「（仅扩展）」标；ai_chat.js 按 `HOST_ACTION_IDS` 过滤（selection 混入扩展 id
    静默跳过——宿主球不渲染空泡）。
- **验证**：test_buddy_page.py 12/12（fixture=内存真值源模拟 moon-well R260 归一口径；
  新增 ext_only 目录/扩展 id 混选/懒迁移自愈+幂等/moonwell_down 兜底+POST 502；原
  view_settings 读归一用例改挂 moonwell_down——迁移后该路径只活在离线兜底）。
- **文档四问**：L1 不动（页面文案未变版式）；L2 契约在 moon-well R260 侧；LLD 不单开
  （本节+requests 承载，代理薄层无独立设计面）；台账 requests.md 294 回填。
- **发布范围**：push develop（fnOS webhook 自动部署 dev）；未动 release/生产——三仓
  （moon-well R260 / 本仓 R294 / magiclens R70）齐后 dev 端到端验收，生产随批次。
- **状态**：验收待三仓齐；PingCode idea 未建待用户令（R289 等同口径）。

**台账总结**：`requests.md` 第 294 条由 `claim.sh` 占号即 push（`9426ee99`）；response.md
写入本节未超窗口。冲突记录：无撞号。另有工作区预存未跟踪杂项文件（剪贴板使用说明.txt）
非本条产物，未纳入提交。

