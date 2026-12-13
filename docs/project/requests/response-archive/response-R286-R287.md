# 对话回应归档 · R286–R287

> 原样搬移自 `response.md`，不改写。

## R286 · 生词悬停释义卡：去掉「问号指针」，悬停即出释义（2026-11-06）

**对 R286 的回应**：用户 12:41 截图「magicbook 划词翻译显示问号」，并在四个形态里选定
「悬停弹 MagicLens 同款气泡」。R284 否决的是**形态**（原生 tooltip / 自绘小卡），
本轮按参考图重做，并把用户实际看到的「问号」这一层一并处理。

- **「问号」不是文案，是指针**：`.reading-vocabulary-unknown{cursor:help}` 让鼠标一停生词
  就变成问号指针；而 `span.title` 自 R268 已下线，悬停没有任何释义落点。父页 `reader.css`
  与注入 iframe 的 `READER_TOOLS_STYLE` 两处同改 `pointer`（R268 的教训：只改一处等于没改）。
- **卡片形态**：`.reading-vocab-card`（白卡 + 词条 + 释义 + `译/详/🔊/认识/生词/AI/✕` 胶囊），
  挂父页 body、坐标按 `frameElement` 换算，与划词气泡同一套口径；悬停 140ms 确认后弹出，
  触屏点一下弹出。关闭路径：✕ / Esc / 翻页 / 点卡外 / 正文 mousedown / 正文滚动 /
  「标认识」成功后；与划词气泡互斥（开卡收气泡，拖选出译文收卡）。
- **顺手挖出一个真 bug**：`ReaderSelection.setHost` 只接了 `markVocabulary` /
  `buildSpeechUtterance`，装配层一直在传的 `getWordRecord` / `applyWordRecord` /
  `startWholeBookProgressPolling` 被静默丢弃——于是「＋标生词」不画波浪线、「－标认识」
  不拆线、＋/－ 高亮永不亮，卡片也读不到 `record.gloss`。本轮补接三条通道，
  并把气泡 ＋/－ 与卡片「认识/生词」收敛到同一个 `markWord()`。
- **计费边界**：卡片释义取 analyze 回传的词典首义项（零请求零计费）；缺释义时**不**自动
  发翻译请求（单词未命中词典会走 LLM 计费，悬停不能悄悄扣积分），由用户点「译」显式触发。
- **验证**：`tests/test_r286_vocab_hover_card.py` 6 例；定向回归 25 passed；阅读器/词汇
  子集 273 passed（`test_reading_tts_service.py` 的 44 例为 pytest tmpdir 在沙箱里的
  `FileExistsError`，develop 上同样复现，与本轮无关）；无头 Chrome 加载真实 JS/CSS 冒烟，
  卡片形态与参考图一致。**未真机**：真实 EPUB 分栏、深色主题对比度、触屏点按待线上验收。

**台账总结**：`requests.md` 第 286 条本处回填；`response.md` 写入前 10 节、本次 11 节，
按「写入即检查」把最旧一节 R275 原样搬入 `response-archive/response-R275.md` 并在顶部
归档索引登记，窗口回到 10 节。编号：285 已被「Buddy 头顶滚动复习气泡」占号（并行会话），
本轮取 286；无撞号、无冲突分支。

## R287 · 划词翻译与生词划线拆成两条独立功能（2026-11-06）

**对 R287 的回应**：R286 上线半小时后用户补全口径——不是修 bug，是纠形：

> 「划词翻译和生词划线是两个功能。生词划线仅自动标识生词即可，若用户打开了生词自动翻译
> 显示开关，生词后（里）显示词义。划词翻译适用于任何地方，不仅限于生词。未标注生词的单词
> 也可以。划词如果是英文单词，自动翻译。如果非英文单词，需要点击译字才翻译（避免用户只是
> 为了选中复制等其他非翻译场景浪费 token）。」

对照代码，R286 有三处不符，本轮全部改掉：

- **两条功能解耦**：`translateSelection` 去掉 `readingVocabularyEnabled` 依赖——关掉生词功能，
  划词翻译照常可用（此前被生词开关绑死）。
- **单词自动、非单词点译**：新增 `openTranslationFor()` 作为唯一入口。单个英文单词打开即请求；
  非单词只出原文预览 + `译`/`AI`，**一个请求都不发**，点「译」才发。此前任何选区都直接送 LLM，
  用户框选长段只为复制时也照烧 token。
- **悬停生词不再另造 UI**：删除 R286 的 `.reading-vocab-card`（DOM/样式/状态/导出 + `epub.js`
  三处钩子），`bindVocabHover` 140ms 确认后把 span 矩形喂给 `openTranslationFor`——内容就是
  那一次划词翻译的结果，同一个气泡、同一份自动隐藏与关闭路径。触屏点一下等价于悬停。
- 保留 R286 的两项附带修复：`cursor:help → pointer`（父页 + 注入 iframe 两处）、`setHost`
  补接 `getWordRecord`/`applyWordRecord`/`startWholeBookProgressPolling`。

**验证**：`tests/test_r287_selection_vs_vocab.py` 7 例；定向回归 26 passed。无头 Chrome 加载
真实 JS/CSS 冒烟（`$.ajax` 打桩计数）：悬停生词 1 条 POST 并出译文；选中英文句子 0 条 POST，
只出 `译`/`AI`；选中中文 0 条 POST；点「译」后 1 条 POST 出结果。**未真机**：触屏点按与真实
EPUB 分栏定位待线上验收。

**文档**：`reading-vocabulary.md` 重写为「两条独立功能 + 一条链路两种触发 + 历史沿革」，把
三处过期事实一并修正——① 概述里的「学习记录」（字段 R139 已删）；② 「三端点暂无前端调用方」
（一直有调用方）；③ §2 里与悬停并存的「点击弹释义 + 上次：书·章节」（2026-09-14 就下线了）。
L1 `readme/reading.md` 拆成两条用户文案；L2 `reading/interface.md` 同步修正。R286 的 LLD
与需求基线小节均标注「已被 R287 取代」，不重写正文。

**台账总结**：`requests.md` 第 287 条本处回填；`response.md` 写入前 10 节、本次 11 节，把最旧
一节 R277 原样搬入 `response-archive/response-R277.md` 并登记索引，窗口回到 10 节
（R276 早已由并行会话的 R285/R286 merge 轮转归档，本轮复核未重复）。

**补记（14:20，用户当场纠正）**：上文「扩展侧没有 hover」是我的错判，纠正三点——
① magiclens **R20/R21 本来就实现了「悬浮生词即出划词气泡」**（`highlight.js` 的
`onMouseMove` → `__magicLensShowWordBubble(word, rect, 'hover')`，200ms 稳定延迟 / 150ms
离词宽限），② **R24 起支持同源 iframe 内悬浮**（书页正文正是这种 iframe，矩形按 `frameElement`
叠加到顶层视口），③ 命中范围与内置一致，只对**已高亮（生词）**的 `nodeRaws` 生效。
所以「扩展接管高亮 → 内置不画线 → 悬停没人管」这个担心不成立：接管期间悬停也归扩展，
用户那句「两者功能一致，留一个」正是现状——同一页面任何时候只有一个气泡属主。
改动仅文档：修正 R287 LLD 的错句、在 `reading-vocabulary.md` 的历史沿革里记下扩展侧悬停的
版本坐标（R20/R21、R24、R37、R57），免得下次又把「扩展没悬停」当成待办重新实现一遍。

**补记（14:25，口径落定）**：扩展接管高亮时「生词行内释义」开关不生效——用户判定为**不重要、
默认也不启用**，只把结论写进文档，不改代码、不给扩展加浮层、也不在正文里插 span（那会扰乱
扩展的 token 区间）。已记入 L1 `readme/reading.md`、L3 `reading-vocabulary.md` §2.1 与概述表、
需求基线 §R287 第 5 条，作为**已知限制**（不是待办）。

---
