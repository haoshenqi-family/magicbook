# 伙伴动画皮肤（L3）

> R301（2026-12-27）实现说明；R302（2026-12-27）补充 dev 加载超时与 MinIO 入口修复。读者：修改 Buddy 动画或资源治理的人。本次实现与验收见 [`r301-buddy-petdex-sprite`](../../../project/iterations/2026-12-buddy-sprite/r301-buddy-petdex-sprite/lld.md)、[`r302-buddy-sprite-load`](../../../project/iterations/2026-12-buddy-sprite/r302-buddy-sprite-load/lld.md)。

## 范围

- 共用渲染器：`cps/static/js/buddy-sprite.js`，暴露 `window.MBBuddySprite.attach(canvas, sprite, options)`。
- 接入点：全站 FAB（`ai_chat_panel.html` + `ai_chat.js`）与 `/buddy` 花名册（`buddy.html` + `buddy.js`）。
- moon-well 只下发 `sprite` 元数据；图片仍存 MinIO `buddy/`，浏览器只经登录后的 `/ajax/buddy/image` 同源代理读取。
- 动画不改变 AI、记忆、积分、邮件、快捷动作、拖拽与伙伴领取/装备业务；它只在静态图加载成功后接管显示。

## 当前资源

当前仅 4 个现有伙伴位带 `sprite`，没有新增伙伴 code：

| 伙伴位 | Petdex v1 来源 | 作者 | MinIO 对象 |
| --- | --- | --- | --- |
| `dobby` | `dobby-3` | Archit G. | `buddy/dobby-sprite-7b029697515f.webp` |
| `hedwig` | `nappy-owl` | wc H. | `buddy/hedwig-sprite-c7e3c17589b1.webp` |
| `harry` | `desktop-pet-magic-pixel-refined` | 焘 汪. | `buddy/harry-sprite-c2edef8eea70.webp` |
| `hermione` | `xingsha` | zyu | `buddy/hermione-sprite-ac54541c9a59.webp` |

- 4 份 manifest 均无明确再分发许可，moon-well `deploy/buddy_sprite_sources.json` 统一登记为 `internal-testing-only`；公开或商业使用前必须取得授权或替换。
- `hedwig/harry/hermione` 的动画是外形相近的白猫头鹰、少男巫师与女巫，不冒称官方授权角色；来源与 SHA-256 见 [buddy-ip-risk.md](buddy-ip-risk.md)。
- 二进制 atlas 不入 Git；对象名带内容哈希，更新动画必须换 key。
- R302 起 MinIO 上的交付对象是 Pillow `quality=85` 重编码的 WebP（约 7.1MB → 2.1MB，1536×1872 布局不变）；原始下载对象的 SHA-256 留在 moon-well `deploy/buddy_sprite_sources.json` 的 `sourceSha256`，交付对象哈希即对象名后缀。

## 数据契约

`BuddyVO.sprite` 为可空对象：

```json
{
  "format": "PETDEX_V1",
  "url": "https://minio.example/magicbook/buddy/dobby-sprite-7b029697515f.webp",
  "columns": 8,
  "rows": 9,
  "frameWidth": 192,
  "frameHeight": 208
}
```

- `sprite` 缺失、`url` 为空、`format` 未知或任一布局值不等于 8/9/192/208 时静默忽略。
- atlas 实际像素必须严格等于 1536×1872；不是该尺寸就不接管。
- `sprite.url` 只经 `buddyImageProxyUrl()` 包装进 `/ajax/buddy/image?src=...`，绝不直接进入 `Image.src`。
- 旧静态 `imageUrl/fullImageUrl` 和伙伴拥有/装备语义始终保留；旧 magicbook 与 MagicLens 可忽略新增字段。

## Petdex v1 帧表

整图 8 列 × 9 行，每帧 192×208、整图 1536×1872。状态表固定在 `MBBuddySprite.SPEC`，升级必须显式改代码与测试，不跟随上游漂移。

| 状态 | 行 | 帧数 | 周期 |
| --- | ---: | ---: | ---: |
| `idle` | 0 | 6 | 1100ms |
| `running-right` | 1 | 8 | 1060ms |
| `running-left` | 2 | 8 | 1060ms |
| `waving` | 3 | 4 | 700ms |
| `jumping` | 4 | 5 | 840ms |
| `failed` | 5 | 8 | 1220ms |
| `waiting` | 6 | 6 | 1010ms |
| `running` | 7 | 6 | 820ms |
| `review` | 8 | 6 | 1030ms |

渲染器用 Canvas 2D 每帧清空 192×208 后按 `(col*192, row*208, 192, 208)` 裁切；一个控制器最多一条 `requestAnimationFrame`。`running-* / jumping / running` 仅识别，当前不绑定业务事件。

## 状态映射

渲染器只接受 3 个持续态键，并映射到 Petdex 行：

| 调用方状态 | 播放行 | 触发点 |
| --- | --- | --- |
| `idle` | `idle` | 默认/活动恢复 |
| `thinking` | `review` | `beginThinking()`；`stopThinking()` 按当前 DOM 状态回落 |
| `waiting` | `waiting` | FAB 45 秒无操作；鼠标、键盘、点击或触摸活动恢复 |

一次性状态优先级最高，播完回到当前持续态：

- `trigger("waving")`：可见伙伴收到站内信；隐藏态不调用主体动画，仅保留唤回角标。
- `trigger("failed")`：聊天 SSE `error` 或请求异常收尾；错误提示本身不改。

加载尚未完成时，持续态与最近一次一次性态分别保存在控制器内，加载成功后再应用；`destroy()` 取消 rAF、计时器、监听与 Canvas 内容。

## 加载与降级

1. `attach` 先验证元数据与同源代理 URL，再设置 Canvas 内部分辨率并创建 2D context。
2. `new Image()` 经代理加载 atlas；`onload` 后调用 `image.decode()`。代理校验收到的公网 MinIO 白名单后，服务端优先用 `MINIO_ENDPOINT` 内网取对象（不绕公网反代），响应带 `Cache-Control: private, max-age=86400`。
3. 只有解码成功且 `naturalWidth===1536 && naturalHeight===1872` 才移除 Canvas 的 `hidden`、画首帧并触发 `onReady`。
4. 4xx/5xx/网络断开、30 秒超时、解码失败、尺寸不符、浏览器不支持 Canvas 2D、rAF 或 `Image.decode`，都调用一次 `onUnavailable`。
5. FAB 必须等静态图 `onload` 和 sprite `onReady` 都成立才加 `has-sprite`；`onUnavailable`、静态图失败或重新加载 catalog 都会去掉 `has-sprite`。旧 `<img>` 始终留给静态降级，不删除。
6. 花名册不删除 `<img class="buddy-avatar">`；sprite ready 才在 stage 上加 `buddy-sprite-ready`，CSS 隐藏静态图。失败回到静态图。

## 暂停与减少动效

- `prefers-reduced-motion: reduce`：绘制当前状态第 0 帧，不启动 rAF；一次性状态只用计时器在周期结束后回落。
- `document.visibilityState === "hidden"`：所有控制器取消 rAF；页面恢复可见时重置状态计时并只恢复一条循环。
- FAB 隐藏：`pauseBuddySprite(true)`，复原时继续；不会在不可见区域空转。
- `/buddy` 用 `IntersectionObserver` 观察每张卡片的 avatar stage，离屏暂停、回视口恢复；多张卡片各自持有控制器，不共享可变状态。
- 页面 `pagehide` 或花名册重绘前先 `destroy()` 旧控制器，防止重复 rAF 和旧 DOM 回调。

## 安全边界

- 生产 JS/模板不含 `petdex.dev` 或 `assets.petdex.dev` 请求；不访问 Petdex API、CLI 或桌面端。
- `img-src` 仍只允许 `'self'` 与 `data:`，不把 MinIO 源开放给浏览器 `<img>`；`media-src` 的 MinIO 源清单与 Buddy 图片代理白名单新增家庭直连 `https://minio.home.haoshenqi.top:47888`（R302），仍限定 `/magicbook/buddy/` 前缀与已有三源并列。不新增桶或对象前缀。
- 渲染器不读取/写入 localStorage、sessionStorage、cookie 或用户内容；Canvas `aria-hidden="true"`，可访问名称仍由 FAB 按钮或卡片文本提供。
- Canvas `pointer-events:none`，不改变 FAB 命中区、快捷气泡、拖拽、邮件信封和隐藏/唤回几何。
- 精灵像素只从受控同源位图读取，不接受 SVG、HTML 或客户端上传的帧元数据。

## 验证

- `tests/test_buddy_sprite_r301.py`：帧表与状态映射运行时断言、代理加载、尺寸拒绝、reduced-motion、visibility 暂停、模板接入与静态语义守卫。
- 回归：`test_buddy_page.py`、`test_buddy_animations_r244.py`、`test_mail_ui_r243.py`、`test_csp_media.py`。
- 语法：`node --check cps/static/js/buddy-sprite.js cps/static/js/ai_chat.js cps/static/js/buddy.js`。
- 资源：moon-well `deploy/validate_buddy_sprite.py` 与 `deploy/test_validate_buddy_sprite.py`。
