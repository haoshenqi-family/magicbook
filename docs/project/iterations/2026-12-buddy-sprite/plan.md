# 迭代计划：2026-12 Buddy 动画皮肤 PoC

> 状态载体 = 本文件工作项行首 + 两仓 `requests.md`；开发与本地定向验证已完成，待提交/部署和 dev 真机验收。

## 目标

以最小跨仓改动验证 Petdex 宠物包能否安全、稳定地成为 Magicbook Buddy 的动画皮肤：按用户 2026-12-27 最新要求，给现有 `dobby/hedwig/harry/hermione` 四个伙伴位接入精选 Petdex v1 8×9 atlas，在 `/buddy` 花名册与全站悬浮 Buddy 播放；`robot` 等其余伙伴保持静态，旧静态头像始终作为即时显示、无感降级和回滚路径。

## 工作项

| 工作项 | 仓 | 设计 | 状态 |
| --- | --- | --- | --- |
| moon-well R277 Buddy 元数据支持 Petdex 标准 8×9 动画皮肤 | moon-well | [LLD](../../../../../moon-well/docs/project/iterations/2026-12-buddy-sprite/r277-buddy-petdex-sprite/lld.md) | **In progress**（实现完成，待部署验收） |
| magicbook R301 Buddy 引入 Petdex 标准 8×9 动画皮肤（第一阶段 PoC） | magicbook | [HLD](./r301-buddy-petdex-sprite/hld.md) · [LLD](./r301-buddy-petdex-sprite/lld.md) · [AC](./r301-buddy-petdex-sprite/ac/acceptance.md) | **In progress**（实现完成，待部署验收） |
| moon-well R278 Buddy 动画皮肤资产瘦身与 MinIO 入口配套 | moon-well | [LLD](../../../../../moon-well/docs/project/iterations/2026-12-buddy-sprite/r278-buddy-sprite-assets/lld.md) | **In progress**（修复 R301 验收发现的加载超时） |
| magicbook R302 修复 Buddy 动画皮肤加载超时回退静态图 | magicbook | [LLD](./r302-buddy-sprite-load/lld.md) · [AC](./r302-buddy-sprite-load/ac/acceptance.md) | **In progress**（修复 R301 验收发现的加载超时） |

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
- 当前不提交、不部署；登录态、dev、移动端、页面隐藏/恢复、减少动效与 404 降级仍待两仓部署后的真机验收。
