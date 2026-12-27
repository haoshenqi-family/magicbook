# 伙伴 IP 风险登记（L3）

> R216（2026-10-23，MAGICBOOK-223 / MB-15）按用户拍板建立：**内测保留现有哈利波特 Q 版角色，本条不改代码、不改角色数据**；正式对外发布前须换为原创形象。
> 本文是风险登记与替换点清单，不构成法律意见。相关：L1 [companion.md](../../readme/companion.md)、本次实现 [lld.md](../../../project/iterations/1.0/r216-onboarding-prefs/lld.md)。

## 1. 当前事实

伙伴定义种子在 moon-well，共 9 只（启动时按 `code` 幂等 upsert）：

| code | 展示名 | 稀有度 | 获取方式 | 是否 HP 派生 | 资产对象 |
| --- | --- | --- | --- | --- | --- |
| `robot` | 机器人 | —（默认） | DEFAULT | 否（本站原创） | `buddy/robot-{full,head}.png` |
| `neville` | 纳威 | COMMON | ACHIEVEMENT | 是 | `buddy/neville-{full,head}.png` |
| `ron` | 罗恩 | COMMON | ACHIEVEMENT | 是 | `buddy/ron-{full,head}.png` |
| `hedwig` | 雪鸮 | RARE | CLAIM（新用户可领） | 是 | `buddy/hedwig-{full,head}.png` |
| `hermione` | 赫敏 | RARE | ACHIEVEMENT | 是 | `buddy/hermione-{full,head}.png` |
| `dobby` | 多比 | EPIC | ACHIEVEMENT | 是 | `buddy/dobby-{full,head}.png` |
| `snape` | 斯内普 | EPIC | ACHIEVEMENT | 是 | `buddy/snape-{full,head}.png` |
| `harry` | 哈利 | LEGENDARY | ACHIEVEMENT | 是 | `buddy/harry-{full,head}.png` |
| `dumbledore` | 邓布利多 | LEGENDARY | ACHIEVEMENT | 是 | `buddy/dumbledore-{full,head}.png` |

- 种子唯一事实源：moon-well `src/main/java/top/haoshenqi/magicbook/buddy/service/BuddyDefinitionService.java`。
- 资产不入 git，存 MinIO `magicbook` 桶 `buddy/` 前缀；上传脚本 `moon-well/deploy/upload_buddy_assets.py`。
- 除 `robot` 与 `hedwig`（新用户领取）外，其余 7 只在花名册中显示为「成就解锁」，本期不可领取。

### 1.1 R301 新增动画素材（2026-12-27）

用户明确要求使用哈利·波特相关 Petdex 宠物接入现有伙伴位。当前仅映射到已有 code，不新增伙伴；4 份来源均未发现明确再分发许可，按 **internal-testing-only** 登记。

| 伙伴位 | Petdex 来源 / 作者 | MinIO sprite 对象 | SHA-256 | 判定 |
| --- | --- | --- | --- | --- |
| `dobby` | `dobby-3` / Archit G. | `buddy/dobby-sprite-7b029697515f.webp` | `7b029697515f07a480fbc539f4894b08d854cc3b9fbdc60ab65eeae128af2239` | HP 相关社区素材，无明确再分发许可 |
| `hedwig` | `nappy-owl` / wc H. | `buddy/hedwig-sprite-c7e3c17589b1.webp` | `c7e3c17589b14e4114d578861bb90b949ff74ea225053bc1b188eca956c15e60` | 白猫头鹰近似形象，不冒称官方 Hedwig |
| `harry` | `desktop-pet-magic-pixel-refined` / 焘 汪. | `buddy/harry-sprite-c2edef8eea70.webp` | `c2edef8eea7020ba992438ea6359cf61e1d2210105d19403d5e800230d8ad7c7` | 少男巫师近似形象，不冒称官方 Harry |
| `hermione` | `xingsha` / zyu | `buddy/hermione-sprite-ac54541c9a59.webp` | `ac54541c9a59bfeb4c3db6a55b0e9c307ec352895b80ce9014806d3b3a877895` | 女巫近似形象，不冒称官方 Hermione |

- 来源与作者逐项登记在 moon-well `deploy/buddy_sprite_sources.json`；4 份 manifest 均未提供授权书或再分发许可。
- R302 为避免 dev 加载超时，将 4 份 atlas 以 WebP `quality=85` 重编码（布局不变、约 7.1MB → 2.1MB）后另行上传；上表为当前交付对象与其 SHA-256，原始 Petdex 对象的哈希保留在来源台账 `sourceSha256/sourceObject`。权利边界不因重编码改变。
- 这些动画只允许在现有内测边界内验证；会扩大角色曝光面，**公开注册、对外宣传、商业化、上架前必须删除/替换，风险高于仅保留静态头像时**。

## 2. 风险

| 项 | 说明 |
| --- | --- |
| 权利来源 | 8 个角色的名称、形象与设定来自 Harry Potter 系列，权利归 J.K. Rowling、Warner Bros. 等权利人；仓库内没有授权记录 |
| 使用场景 | 伙伴头像会出现在阅读器悬浮按钮、`/buddy` 花名册、`/me` 伙伴卡与引导文案中，属于对外可见的产品界面 |
| 当前边界 | 站内内测、非公开注册、无商业售卖时可作为临时素材；**一旦公开注册、对外宣传、上架应用商店或商业化，风险不可接受** |
| 主要风险 | 著作权（角色形象/美术）、商标（名称/标识）、角色形象的商品化权；即使免费使用也不等于获得授权 |
| 触发条件 | 公开邀请链接、公开发布截图/视频、应用商店上架、任何收费或赞助 |

**结论：这是一条已接受的临时风险，不是已解决的风险。** 在替换完成前，不应把伙伴角色作为对外卖点。

## 3. 未来替换点（按依赖顺序）

### 3.1 角色数据与展示名

- moon-well `BuddyDefinitionService.seedDefs()`：`code` / `name` / `rarity` / `unlockType` / `sortOrder`。
- `buddy_def` 表由启动 upsert 刷新展示属性；**不会删除旧 code**，替换后需单独清理旧行。
- `user_buddy` 以 `buddy_code` 记录用户拥有关系；换 code 必须迁移，否则用户丢失伙伴。

### 3.2 美术资产

- MinIO 对象名与 code 对齐：`buddy/<code>-full.png`、`buddy/<code>-head.png`。
- 上传走 `moon-well/deploy/upload_buddy_assets.py`；替换后确认 18 张静态图（9 只 × 2）和 4 个 `*-sprite-<sha12>.webp` 对象都已替换/清理。
- 头像用于 FAB 与 `/me`，全身图用于 `/buddy` 花名册；两张图都要换，不能只换一张。
- R301 的 4 个 sprite 对象由 `BuddyDefinitionService` 播种、经 `/ajax/buddy/image` 同源代理渲染；删除或替换时必须同步清空 `buddy_def.sprite_format/sprite_object` 或换对象 key。

### 3.3 前端硬编码

| 位置 | 现状 | 替换动作 |
| --- | --- | --- |
| `cps/static/js/onboarding.js` | `#buddy-claim-hedwig` 选择器；步骤标题「Claim your snowy owl」；正文点名 Hedwig | code 变化时同步改选择器；文案改为原创角色名 |
| `cps/templates/i18n_seed.html` | `Claim your snowy owl`、`Hedwig is free…`、`Claim your first companion — a snowy owl…` | 删旧 msgid、加新文案 |
| `cps/translations/zh_Hans_CN/.../messages.po` | 上述三条的中文 | 同步增删并重编译 `.mo` |
| `cps/static/js/buddy.js` / `me.js` | 展示服务端 `name` / `imageUrl`，无角色名硬编码 | 数据换掉即可，无需改代码 |
| 测试 | `tests/test_onboarding_tour.py` 可能断言雪鸮文案；`tests/test_buddy_page.py` 断言花名册结构 | 按新角色更新断言，保留结构守卫 |

### 3.4 引导与入口

- `STEPS_BUDDY` 的锚点由花名册按钮 id `buddy-claim-<code>` 决定；换 code 必须同步 `sel`。
- 新用户领取入口若仍保留「免费领一只」，应换成原创角色，且避免使用「雪鸮」等指向性描述。

## 4. 替换策略（二选一）

| 方案 | 做法 | 优点 | 代价 |
| --- | --- | --- | --- |
| A. 保留 code，只换展示 | 改 `name`、换 MinIO 图、改文案 | 不动 `user_buddy`，改动最小 | code/URL 仍含 `harry` 等痕迹，不能彻底去 IP |
| B. 新 code + 数据迁移 | 新建原创 code，迁移 `user_buddy.buddy_code`，删除旧 `buddy_def` 与旧对象 | 界面、网络请求、对象名都不再出现原角色 | 需要一次性 DB 迁移与资产重传 |

**建议**：正式对外发布前用 **B**；A 只适合极短的过渡窗口，且不能用于任何对外物料。

## 5. 对外发布前检查清单

- [ ] 原创角色设定与美术来源可追溯（自制/委托合同/授权书），记录权利归属。
- [ ] `BuddyDefinitionService` 与新资产替换完成，`buddy_def` / `user_buddy` 迁移并验证。
- [ ] 全仓搜索 `harry|hedwig|hermione|dumbledore|snape|dobby|neville|ron`（代码、i18n、测试、文档）无残留可见引用。
- [ ] MinIO `buddy/` 下无旧角色对象；CDN/浏览器缓存已失效。
- [ ] 4 个 `*-sprite-<sha12>.webp` 对象、来源台账和 `buddy_def.sprite_*` 已同步替换或清空，浏览器不再请求旧 sprite。
- [ ] 对外截图、宣传文案、应用商店素材不含旧角色。
- [ ] 本文件更新为「已替换」，记录替换日期与 commit。

## 6. 责任与时限

- **责任人**：产品所有者（用户）。
- **时限**：不晚于首次公开注册/对外发布；当前内测阶段保持登记状态。
- **触发复审**：公开注册、对外宣传、商业化、或收到权利人通知时立即复审。
- **本条不做什么**：R216 不修改任何角色数据、图片或 `BuddyDefinitionService`；只改伙伴页文案，说明「伙伴 = AI 阅读入口的脸」。
