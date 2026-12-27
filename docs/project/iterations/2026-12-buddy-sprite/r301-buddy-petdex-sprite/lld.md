# LLD · R301 Buddy Petdex 标准 8×9 动画皮肤

> 状态：已上线（2026-12-27；开发 `2bd52e8b`，release merge `b0af9a5b`，生产 tag `release-20261227-b0af9a5`）
> 需求基线：`docs/product/companion/requirements.md` §6.2
> HLD：[`hld.md`](./hld.md) · 跨仓 moon-well R277 · AC：[`ac/acceptance.md`](./ac/acceptance.md)

## 1. 改动范围

| 文件/区域 | 改动 |
| --- | --- |
| `cps/static/js/buddy-sprite.js`（新增） | 校验 Petdex v1 元数据、预载同源 atlas、Canvas 逐帧播放、状态切换、可见性/减少动效暂停、失败回调 |
| `cps/templates/ai_chat_panel.html` | FAB 内加入隐藏的 192×208 Canvas，并在 `ai_chat.js` 前加载渲染器 |
| `cps/static/js/ai_chat.js` | `loadBuddyFab` 优先接 sprite，失败保留静态图；把思考/闲置/收信/失败事件映射到渲染控制器 |
| `cps/templates/buddy.html` / `cps/static/js/buddy.js` | 花名册卡片为带 `sprite` 的伙伴增加 Canvas 预览，静态图始终保留为底图/降级 |
| `cps/static/css/ai_chat.css` / `cps/static/css/buddy.css` | 透明叠放、Canvas 尺寸、`has-sprite`/`has-sprite-ready` 显隐；不改 FAB 命中区与气泡几何 |
| `tests/test_buddy_sprite_r301.py`（新增） | 契约、状态映射、降级、CSP、无外部域名、减少动效与模板接入守卫 |
| `ops/tools/integration-suite/` | 在登录态 Buddy 读取用例中断言 4 个 sprite 元数据、静态伙伴回落与同源 atlas 200/Content-Type；无新路由，矩阵不变 |
| 文档 | 需求基线本仓 R301、moon-well 契约、L1/L2/L3 与本 LLD/AC |

**不改**：moon-well 伙伴拥有/装备/领取接口、magicbook `/ajax/buddy/*` 路由、CSP、MagicLens、AI 对话/记忆/计费、站内信、快捷动作和引导。

## 2. 跨仓契约

moon-well R277 在既有 `BuddyVO` 中增加可空 `sprite`；原字段永远保留：

```json
{
  "code": "dobby",
  "imageUrl": "https://minio.example/magicbook/buddy/dobby-head.png",
  "fullImageUrl": "https://minio.example/magicbook/buddy/dobby-full.png",
  "sprite": {
    "format": "PETDEX_V1",
    "url": "https://minio.example/magicbook/buddy/dobby-sprite-e934d67b8654.webp",
    "columns": 8,
    "rows": 9,
    "frameWidth": 192,
    "frameHeight": 208
  }
}
```

- `sprite` 为 `null` 或缺省时按静态伙伴处理。
- 第一阶段只认 `format === "PETDEX_V1"`；格式未知、字段类型不对或任一布局值不等于标准值，直接忽略 `sprite`，不抛异常。
- `columns/rows/frameWidth/frameHeight` 是服务端契约的冗余校验点；客户端仍以 `PETDEX_V1` 固定常量核对，避免只信单个枚举。
- atlas 经现有 `/ajax/buddy/image?src=<encoded>` 取回；该路由已经要求登录并限制到 MinIO `buddy/` 前缀。不得把 `sprite.url` 直接塞入 `<img src>` 或 `fetch`，否则 Canvas 会跨域污染或绕过同源兜底。

## 3. 渲染器

### 3.1 Petdex v1 常量

```js
var SPEC = {
  columns: 8,
  rows: 9,
  frameWidth: 192,
  frameHeight: 208,
  width: 1536,
  height: 1872,
  states: {
    "idle":          { row: 0, frames: 6, durationMs: 1100 },
    "running-right": { row: 1, frames: 8, durationMs: 1060 },
    "running-left":  { row: 2, frames: 8, durationMs: 1060 },
    "waving":        { row: 3, frames: 4, durationMs: 700 },
    "jumping":       { row: 4, frames: 5, durationMs: 840 },
    "failed":        { row: 5, frames: 8, durationMs: 1220 },
    "waiting":       { row: 6, frames: 6, durationMs: 1010 },
    "running":       { row: 7, frames: 6, durationMs: 820 },
    "review":        { row: 8, frames: 6, durationMs: 1030 }
  }
};
```

状态帧数与时长跟 Petdex 现行 v1 规范同源；`tests/test_buddy_sprite_r301.py` 用字面量守卫，升级规范必须显式改本表并补迁移，不接受静默跟随上游。

### 3.2 对外 API

新增全局模块 `window.MBBuddySprite`，不依赖 jQuery：

```js
var controller = window.MBBuddySprite.attach(canvas, spriteMeta, {
  proxyUrl: buddyImageProxyUrl,
  paused: false,
  onReady: function () {},
  onUnavailable: function () {}
});

controller.setState("thinking");       // 持续状态
controller.trigger("waving");          // 播完一次后回到当前持续状态
controller.setPaused(true);            // 页面/视口暂停
controller.destroy();
```

`attach` 返回的控制器即使图片尚未就绪也接受状态写入；加载期间记住最近状态。模块只创建自己的 Canvas 2D context 与 `Image`，不读取 cookie、storage 或用户数据。

### 3.3 加载与验证

```text
attach
  -> 校验 meta 的格式与布局常量
  -> new Image().src = same-origin proxy URL
  -> onload + decode 成功
  -> naturalWidth === 1536 && naturalHeight === 1872
  -> 画第一帧，回调 ready，启动 rAF
  任一失败 -> destroy 帧循环，清空 canvas，调 onUnavailable，静态图保持可见
```

严格校验 1536×1872；本阶段不接受缩放后的 atlas，避免缩放产生非整数帧边界。浏览器不支持 Canvas 2D 或 `Image.decode` 时按不可用处理，不 polyfill。

### 3.4 帧调度

- Canvas 内部分辨率固定为 192×208，CSS 缩放适配当前 56px FAB；不改变按钮命中区。
- 每帧用 `ctx.clearRect(0, 0, 192, 208)` 后 `drawImage(atlas, col*192, row*208, 192, 208, 0, 0, 192, 208)`。
- `requestAnimationFrame` 提供时间戳，`elapsed = (now - stateStartedAt) % durationMs`，`frame = min(frames-1, floor(elapsed / durationMs * frames))`；循环态持续，短暂态达到 `durationMs` 后回落到当前持续态。
- 持续态优先级：`thinking` → `waiting` → `idle`。短暂态 `waving` / `failed` 优先级最高但不改动调用方状态。
- `prefers-reduced-motion: reduce` 时永远只画当前状态第 0 帧，不启动 rAF。
- `document.visibilityState === "hidden"` 或 `setPaused(true)` 时取消 rAF；恢复时重置该状态起始时间并只建一条循环。
- 一个控制器最多一个 rAF；`destroy()` 必须取消 rAF、清空回调与 Canvas，防换伙伴/重渲染后残留循环。

## 4. 悬浮 Buddy 接入

模板在 `#ai-companion-fab` 内、静态 `<img>` 后增加：

```html
<canvas id="ai-companion-fab-sprite" width="192" height="208"
        aria-hidden="true" hidden></canvas>
```

仍是同一个按钮与同一个 `#ai-companion-fab-wrap` 命中区；Canvas `pointer-events:none`。按钮增加 `has-buddy` 表示至少有静态图，增加 `has-sprite` 表示动画已就绪；`has-sprite` 时隐藏 `<img>`，Canvas 才显示。加载失败时永远没有 `has-sprite`，静态图不受影响。

`loadBuddyFab()` 保持现有静态图流程并并行尝试已装备伙伴的 `sprite`：

1. 静态图 probe 成功即原先逻辑，加 `has-buddy`。
2. `equipped.sprite` 通过契约校验时调用 `MBBuddySprite.attach`；ready 后把控制器存入本页单例，加 `has-sprite`。
3. 换页/重新加载先 `destroy()` 旧控制器；不写 localStorage。

现有事件只在关键出口接控制器，不重写状态机：

| 位置 | 接入 |
| --- | --- |
| `beginThinking()` | `setState("thinking")` |
| `stopThinking()` | 按当前 DOM/计时状态刷新 baseState，不直接强设 idle |
| `startFabIdle()` 45s 到期 | `setState("waiting")`；任何活动回调恢复 `idle`（思考中由高优先级压住） |
| `showLetter()` 且伙伴可见 | `trigger("waving")`；隐藏态仍只更新唤回角标 |
| 聊天请求失败收尾 | `trigger("failed")`；成功后恢复基础状态 |
| `prefers-reduced-motion` | 控制器内部处理，调用方不分支 |

CSS 只在 `has-sprite` 下切换显隐并给 Canvas 居中尺寸；保留现有 hover、thinking、sleep、消失/复原与收信信封 CSS，不叠加到 Canvas 上。

## 5. `/buddy` 花名册预览

每张卡片保留 `<img class="buddy-avatar">`，带 sprite 时增加同容器 Canvas：

```html
<div class="buddy-avatar-stage">
  <img class="buddy-avatar" ...>
  <canvas class="buddy-sprite-preview" width="192" height="208"
          aria-hidden="true" hidden></canvas>
</div>
```

`buddy.js` 复用同一 `MBBuddySprite.attach`，只播放 `idle`。图片 ready 后加 `buddy-sprite-ready` 并隐藏静态图；失败保留静态图。使用 `IntersectionObserver` 仅在卡片可见时 `setPaused(false)`，离开视口暂停；页面隐藏由控制器内部处理。伙伴名称、稀有度、领取/装备按钮与 DOM id 不变。

## 6. 静态降级矩阵

| 情况 | 表现 |
| --- | --- |
| moon-well 未返回 `sprite` | 只显示现有静态图，不产生 sprite 请求 |
| `format` 未知或任一布局值不符 | 忽略 sprite，只显示静态图 |
| sprite 图片 4xx/5xx/超时/网络断开 | 图片加载失败，清空 Canvas，保留静态图 |
| 浏览器解码失败或非 1536×1872 | 同上 |
| 静态图也失败 | 沿用现有文字「AI」兜底或裂图隐藏逻辑，不新增空白块 |
| catalog 失败 | 沿用现有静默文字兜底，不新增错误弹层 |
| `prefers-reduced-motion` | 静态图正常或显示 sprite 首帧；不启动循环 |

动画是增强能力，失败不打断聊天；不把“静态图成功”伪报成“动画成功”。

## 7. 资源治理

- 用户已确认沿用现有伙伴位，接入 `dobby / hedwig / harry / hermione` 四份 Petdex v1 社区资源；`robot` 与其他伙伴保持静态，不新增伙伴 code。
- 四个对象 key 形如 `buddy/<code>-sprite-<sha12>.webp`，内容变更必须换 key；其中 `hedwig` 使用白猫头鹰 `nappy-owl`，`harry/hermione` 使用外形相近的巫师/女巫包，不冒称官方授权角色。
- 实际图片继续不入 Git；使用现有 `moon-well/deploy/upload_buddy_assets.py` 上传，`.webp` 已在允许后缀中。
- 新增只读校验脚本 `moon-well/deploy/validate_buddy_sprite.py`：离线校验来源台账必填字段、对象 key 限定在 `buddy/` 且不能穿越目录、实际图像为 PNG/WebP、尺寸 1536×1872、SHA-256 与对象名哈希绑定，以及许可不明时只能标 `internal-testing-only`；不得联网下载 Petdex 资源。
- 4 份来源均未发现明确再分发许可；`moon-well/deploy/buddy_sprite_sources.json` 与 L3 IP 风险登记统一标为 `internal-testing-only`。校验脚本在许可不明时拒绝除内测之外的审批标记。
- 权利来源记录写入 `docs/product/companion/features/buddy-ip-risk.md` 的新增小节；来源 URL、作者、SHA-256、审核日期与使用边界必须可查。公开或商业使用前必须授权或替换。
- 不修改 MinIO bucket policy：对象仍在现有 `buddy/` 前缀内；浏览器继续经已登录的同源代理读取。

## 8. 安全与测试守卫

- 模板和 JS 不得出现 `petdex.dev` / `assets.petdex.dev` 请求；测试扫描生产代码，参考 Petdex 仅可出现在文档。
- CSP 测试断言 `img-src`、`connect-src` 与 `script-src` 不因本功能增加外部源。
- Canvas 只能消费 `/ajax/buddy/image?src=...` 包装后的同源 URL，防止 `drawImage` 污染并复用代理白名单。
- `sprite.url` 只进入 `encodeURIComponent` 包装，不拼 HTML；Canvas `aria-hidden="true"`，可访问名称仍由按钮/卡片提供。
- 新模块不读取/写入 localStorage、sessionStorage、cookie 或任何用户内容。

新增 `tests/test_buddy_sprite_r301.py` 至少守卫：

1. v1 常量：8×9、192×208、1536×1872、九行帧数与时长逐字对齐。
2. 状态映射只引用九个合法状态；第一阶段业务触发仅 `idle/review/waiting/waving/failed`。
3. Canvas 接入在 `ai_chat.js` 之前；`has-sprite` 仅在 ready 后添加，静态 `<img>` 从未删除。
4. 不支持格式、错误布局、同源代理失败均走静态降级分支。
5. reduced-motion、visibilitychange 与 IntersectionObserver 均有暂停/恢复实现。
6. 零 Petdex 外部域名、零 CSP 放宽、零 storage 读写。
7. `/buddy` 与 FAB 共用 `MBBuddySprite.attach`，不出现第二套帧算法。

回归至少执行：

- `tests/test_buddy_sprite_r301.py`
- `tests/test_buddy_page.py`
- `tests/test_buddy_animations_r244.py`
- `tests/test_mail_ui_r243.py`
- `tests/test_csp_media.py`
- 相关 FAB/快捷气泡/阅读器 UI 用例
- `node --check cps/static/js/buddy-sprite.js cps/static/js/ai_chat.js cps/static/js/buddy.js`
- ops 集成套件新增 sprite 元数据/图像代理断言与 `guard.py`

## 9. 发布、回滚与文档四问

### 9.1 顺序

1. 校验 4 份 Petdex atlas，登记来源、作者、许可边界与 SHA-256，上传 MinIO `buddy/`。
2. 上线 moon-well R277；旧 magicbook 忽略新增 `sprite` 字段。
3. 上线 magicbook R301；无 `sprite` 或资源失败时保持静态图。
4. dev 真机验收，再由用户决定是否进正式发布批次。

任意单仓先回滚都不会破坏现有 Buddy；数据库列可空且不删，回滚不执行 destructive DDL。

### 9.2 发布结果

- 2026-12-27 用户确认 dev 验收通过后发布生产；magicbook 正式 tag `release-20261227-b0af9a5`，moon-well 正式 tag `release-20261227-45bb78f`。
- dev 无头浏览器复验 4 张带 sprite 的花名册卡 Canvas 全部 ready 且连续帧不同；生产静态脚本已含 30s 超时，首页 200，MinIO 家庭直连对象 200 `image/webp`。
- FAB、移动端等人工场景以用户验收结论为准；自动化证据见 R301/R302 AC 与本迭代 plan。

### 9.3 文档四问预答

- **L1 用户可见能力变了**：`docs/product/readme/companion.md` 说明支持标准动画皮肤的伙伴会播放动画，静态图兜底。
- **L2 契约变了**：moon-well 对应伙伴/companion 接口说明登记可选 `sprite`；magicbook `docs/product/companion/interface.md` 登记消费与降级口径。
- **L3 实现边界变了**：新增 `docs/product/companion/features/buddy-sprite.md`，记录 Petdex v1 常量、状态映射、代理、暂停与回退。
- **本次怎么实现**：本 LLD；状态在开发/上线里程碑回填。
