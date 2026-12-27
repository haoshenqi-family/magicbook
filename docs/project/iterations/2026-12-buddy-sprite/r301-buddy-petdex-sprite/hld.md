# HLD · R301 Buddy Petdex 标准 8×9 动画皮肤

> 状态：开发中（2026-12-27）
> 需求基线：`docs/product/companion/requirements.md` §6.2
> 跨仓同源：moon-well R277
> 详细实现：[`lld.md`](./lld.md) · 验收：[`ac/acceptance.md`](./ac/acceptance.md)

## 1. 背景与目标

Magicbook 的 Buddy 已能按当前用户装备的伙伴显示静态头像，并已有呼吸、思考、闲置、收信与消失/复原动效；这些动效是 CSS 对静态图片做缩放或位移。Petdex 提供了更适合角色表现的标准宠物包：`pet.json + spritesheet`，其中 v1 固定为 8 列 × 9 行、每帧 192×208，并用固定行表达 `idle`、`running-right`、`running-left`、`waving`、`jumping`、`failed`、`waiting`、`running`、`review`。

本阶段要验证的不是“接一个桌宠应用”，而是：**Petdex 的标准资源格式能否在不引入外部运行时、版权角色和新 AI 链路的前提下，成为 Magicbook 现有伙伴系统的一种展示皮肤。**

目标：

1. 现有 4 个伙伴位 `dobby / hedwig / harry / hermione` 获得 Petdex v1 8×9 动画皮肤，在 `/buddy` 花名册与全站 Buddy 悬浮球播放；`robot` 与其他伙伴继续使用静态图。
2. moon-well 继续是伙伴数据唯一真值；magicbook 只消费元数据并负责浏览器渲染。
3. 任何异常都退回现有静态头像，不破坏 Buddy 的聊天、拖拽、快捷气泡、隐藏/唤回、邮件信封与移动端行为。

## 2. 方案选型

| 方案 | 结论 | 理由 |
| --- | --- | --- |
| 在用户电脑安装 Petdex CLI / 桌面端，再让 Magicbook 读取 | **否决** | 它是本机编码 Agent 的浮动桌宠，不是 Web SDK；用户必须另装应用，且无法覆盖登录用户的 Web 会话 |
| 浏览器运行时读取 Petdex manifest 并热链 `assets.petdex.dev` | **否决** | 引入运行时第三方可用性、隐私、CSP、缓存和审核风险；社区素材权利状态不能靠 manifest 判断 |
| 用户指定的精选资源转存 MinIO，moon-well 扩展伙伴元数据，magicbook 用 Canvas 渲染 | **采用** | 无新外部运行时依赖；沿用现有伙伴真值、装备关系、图片代理与静态兜底；可按版本收敛能力 |

## 3. 系统分工

```mermaid
flowchart LR
    A[用户指定的 4 份 Petdex 包<br/>8×9 atlas] -->|离线校验与来源登记| B[MinIO buddy/*]
    B --> C[moon-well BuddyVO.sprite]
    C --> D[magicbook /ajax/buddy/catalog]
    D --> E[Canvas 帧播放器]
    E --> F[/buddy 花名册]
    E --> G[全站 Buddy 悬浮球]
    B -->|同源 /ajax/buddy/image| E
    D -. sprite 缺失/未知 .-> H[现有静态头像]
    B -. 下载/解码/尺寸失败 .-> H
```

- **Petdex**：只借标准格式与状态语义；运行时不依赖 Petdex Web、CLI、桌面端或 Hook Server。
- **moon-well**：保存伙伴定义中的可选 sprite 元数据，随既有 `/buddy/catalog`、`/buddy/mine` 返回；用户拥有、装备和领取逻辑不变。
- **magicbook**：继续经薄代理取目录，在同源图片代理之后加载 atlas，由独立渲染器播放；静态 `imageUrl/fullImageUrl` 始终保留。
- **MinIO**：资源继续放在 `buddy/` 前缀，复用现有匿名只读范围与 same-origin 图片代理，不增加新桶或域名。

## 4. 第一阶段口径

### 4.1 资源准入

- 只支持 Petdex **v1 8×9** 格式，单帧 192×208，整图 1536×1872；仅 PNG/WebP。
- 第一批按用户 2026-12-27 的明确要求接入 4 份 Petdex 社区资源，只复用现有伙伴 code，不新增伙伴：

| 伙伴位 | Petdex 来源 | 作者 | MinIO 对象 |
| --- | --- | --- | --- |
| `dobby` | `dobby-3`（Dobby） | Archit G. | `buddy/dobby-sprite-e934d67b8654.webp` |
| `hedwig` | `nappy-owl`（白猫头鹰，非官方角色包） | wc H. | `buddy/hedwig-sprite-38bf71fea6f6.webp` |
| `harry` | `desktop-pet-magic-pixel-refined`（少男巫师） | 焘 汪. | `buddy/harry-sprite-eb0a844b7816.webp` |
| `hermione` | `xingsha`（女巫） | zyu | `buddy/hermione-sprite-75523b274b3b.webp` |

- 4 份 manifest 均未提供明确再分发许可，来源台账统一登记为 `internal-testing-only`；只能用于内测，公开或商业使用前必须取得授权或替换为原创素材。
- 对象名包含内容哈希，内容不可变；更新动画时换对象名。来源台账必须可追溯：来源 URL、作者、许可状态、审批边界、审核人、审核日期、SHA-256。二进制资源不入 Git。

### 4.2 状态映射

| Petdex 状态 | Magicbook 事件 | 作用域 |
| --- | --- | --- |
| `idle` | 默认循环 | FAB 与花名册 |
| `review` | AI 正在生成回复 | FAB |
| `waiting` | 45 秒无操作后的闲置态 | FAB |
| `waving` | 收到站内信、伙伴可见 | FAB 短暂播放一次 |
| `failed` | 聊天请求失败结束 | FAB 短暂播放一次 |
| `running-right` / `running-left` / `jumping` / `running` | 本阶段不绑定 | 渲染器识别但不发明业务事件 |

短暂状态播完返回当前持续状态；优先级为“短暂状态 > 思考中 > 闲置 > idle”，不覆盖正在进行的拉取、保存或聊天状态。

### 4.3 动效与降级

- 浏览器用 Canvas 2D 按帧绘制，不用 CSS 背景偏移猜帧，便于精确表达不同状态的帧数与时长。
- `prefers-reduced-motion: reduce` 时只画 `idle` 首帧，不启动逐帧循环。
- 页面不可见或花名册卡片离开视口时暂停；恢复可见且回到视口后继续。
- 旧静态图先走原有加载路径，sprite 只有在图片下载成功、浏览器解码成功、尺寸严格匹配后才接管显示；任意失败都无感留在静态图，不出现裂图或空白。

## 5. 安全、兼容与边界

### 5.1 安全与隐私

- 浏览器只访问同源 `/ajax/buddy/catalog` 与 `/ajax/buddy/image`，不请求 `petdex.dev`、`assets.petdex.dev` 或任何第三方 CDN。
- 不扩大 CSP，不放宽 MinIO 主机/路径白名单；登录校验继续由现有图片代理承担。
- 只接收经审核的位图（PNG/WebP），不接受 SVG、HTML、脚本或客户端上传的 metadata。

### 5.2 兼容

- `BuddyVO` 只增可选 `sprite` 对象，原 `imageUrl` / `fullImageUrl` 的语义与值不变，旧 magicbook、MagicLens 与历史客户端无需同步升级。
- 新 magicbook 遇到未知格式、缺字段或旧 moon-well 时静默走静态图；因此两仓没有强制发布顺序。
- 回滚 magicbook 即回到静态图；回滚 moon-well 后新 magicbook 读不到 `sprite` 也会回落。数据库新增列保持可空，不执行破坏性回滚。

## 6. 明确不做

- 不做 Petdex 图库、在线下载、社区投稿、收藏、搜索或用户换肤后台。
- 不支持 8×11 v2、Petdex CLI 命令、桌面端 hook、Codex/Claude 活动联动。
- 不改 MagicLens 扩展的伙伴球；不新增伙伴、不迁 `user_buddy`、不改领取/装备/积分/成就。
- 不改 AI、记忆、计费、站内信、快捷动作、拖拽、隐藏/唤回与 CORS/CSP。

## 7. 发布与验收

发布顺序为：4 份 atlas 校验并上传 MinIO → moon-well 上线可选元数据 → magicbook 上线渲染器。顺序只影响动画何时可见，任一步缺失都不会影响现有 Buddy；由于素材仅限内测，本项不得作为正式对外发布素材。

最终验收以 [`ac/acceptance.md`](./ac/acceptance.md) 为准；需覆盖前后端单测、契约守卫、集成套件、无第三方请求、静态降级、减少动效、隐藏页面暂停、拖拽/气泡/邮件的回归。
