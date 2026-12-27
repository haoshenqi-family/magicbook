# 迭代计划：2026-12 Buddy 动画皮肤 PoC

> 状态载体 = 本文件工作项行首 + 两仓 `requests.md`；2026-12-27 用户已在 dev 验收通过，四工作项随 `release-20261227-b0af9a5` / `release-20261227-45bb78f` 上线生产。

## 目标

以最小跨仓改动验证 Petdex 宠物包能否安全、稳定地成为 Magicbook Buddy 的动画皮肤：按用户 2026-12-27 最新要求，给现有 `dobby/hedwig/harry/hermione` 四个伙伴位接入精选 Petdex v1 8×9 atlas，在 `/buddy` 花名册与全站悬浮 Buddy 播放；`robot` 等其余伙伴保持静态，旧静态头像始终作为即时显示、无感降级和回滚路径。

## 工作项

| 工作项 | 仓 | 设计 | 状态 |
| --- | --- | --- | --- |
| moon-well R277 Buddy 元数据支持 Petdex 标准 8×9 动画皮肤 | moon-well | [LLD](../../../../../moon-well/docs/project/iterations/2026-12-buddy-sprite/r277-buddy-petdex-sprite/lld.md) | **Completed**（dev 验收通过，生产已上线） |
| magicbook R301 Buddy 引入 Petdex 标准 8×9 动画皮肤（第一阶段 PoC） | magicbook | [HLD](./r301-buddy-petdex-sprite/hld.md) · [LLD](./r301-buddy-petdex-sprite/lld.md) · [AC](./r301-buddy-petdex-sprite/ac/acceptance.md) | **Completed**（dev 验收通过，生产已上线） |
| moon-well R278 Buddy 动画皮肤资产瘦身与 MinIO 入口配套 | moon-well | [LLD](../../../../../moon-well/docs/project/iterations/2026-12-buddy-sprite/r278-buddy-sprite-assets/lld.md) | **Completed**（dev 验收通过，生产已上线） |
| magicbook R302 修复 Buddy 动画皮肤加载超时回退静态图 | magicbook | [LLD](./r302-buddy-sprite-load/lld.md) · [AC](./r302-buddy-sprite-load/ac/acceptance.md) | **Completed**（dev 验收通过，生产已上线） |

## 依赖与边界

- 依赖 moon-well R277 以**向后兼容**方式在 `BuddyVO` 增加可选 `sprite` 对象；原 `imageUrl` / `fullImageUrl` 不改。
- 按用户明确要求接入 4 份 Petdex 社区动画资源并映射到现有伙伴位；4 份均无明确再分发许可，来源台账与 IP 风险登记限定 `internal-testing-only`，公开/商业前必须授权或替换。不访问 Petdex 运行时服务；R302 仅在 CSP `media-src` 增补 MinIO 家庭直连源，`img-src` 保持不放行 MinIO。
- 不改 AI 链、MagicLens、伙伴领取/装备规则、积分/成就、站内信或快捷动作；不新增伙伴 code 与用户数据迁移。
- 资产不入 Git；对象上传现有 MinIO `buddy/` 前缀，上传前校验尺寸、格式、哈希与权利来源。
- 任一仓回滚后旧静态图仍可独立工作；不存在不可逆数据迁移。

## 验收结论

- 2026-12-27 本地定向回归：Buddy/动画/邮件/CSP/阅读器/引导 13 个测试文件共 **141 passed**（含 R301 新增守卫 6 条）；3 个前端 JS `node --check` 通过。
- 4 份 atlas 经 moon-well 离线脚本校验通过，MinIO `magicbook` 桶 `buddy/` 下 `stat_object` 均为 `image/webp` 且大小与上传一致。
- ops 集成矩阵重扫 466 路由、三向对账缺口 0；登录态用例已补 4 伙伴 `sprite` 元数据与同源 atlas HTTP 200/Content-Type 断言。
- 2026-12-27 dev 无头浏览器复验：`/buddy` 4 张卡片 Canvas 全部 ready，相隔 450ms 的帧内容不同；catalog 的 4 个 `sprite.url` 均指向家庭直连 MinIO，图片代理返回 200 `image/webp` 且带 `Cache-Control: private, max-age=86400`，无 JS pageerror / console error。
- 2026-12-27 用户确认 dev 验收通过；全站 FAB、移动端、后台恢复、减少动效与失败降级以用户验收结论为准，不虚报为本轮自动化逐项实测。
- 2026-12-27 生产发布：magicbook merge `b0af9a5b` / tag `release-20261227-b0af9a5`；moon-well merge `45bb78ff` / tag `release-20261227-45bb78f`。两侧构建与本地部署 SUCCESS，运行容器 healthy，生产首页 200、moon-well `/actuator/health` UP，生产 `buddy-sprite.js` 已含 30s 超时，家庭直连 MinIO 对象可直接取到 200 `image/webp`。

## 发布范围

- magicbook 本批只新增 R301–R302，release 基线为上一生产版 `cd8bfbc7`。
- moon-well 因上一生产版停在 R269，本次除 R277–R278 外同时带上 develop 已合并的 R270–R276 既有提交；不把其中未获业务验收的条目代标为完成。
