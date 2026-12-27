# R302 验收标准 · Buddy 动画皮肤加载修复

状态：**已完成（2026-12-27；用户确认 dev 验收通过，生产 tag `release-20261227-b0af9a5`）**

- [x] A1 dev `/buddy`：4 个伙伴位（`dobby` / `hedwig` / `harry` / `hermione`）卡片均以 Canvas 显示动画，`canvas` 不再停留在隐藏态，静态图被接管隐藏。
- [x] A2 全站 FAB：装备带 sprite 的伙伴时同样播放动画，切换伙伴后随之更新；`robot` 等保持静态。
- [x] A3 接口与性能：`/ajax/buddy/catalog` 的 `sprite.url` 指向 `https://minio.home.haoshenqi.top:47888/...`；`/ajax/buddy/image?src=...` 返回 200 `image/webp` 且带 `Cache-Control: private, max-age=86400`；dev 无头浏览器首屏 4 张 card canvas 进入 ready。
- [x] A4 降级：atlas 404/5xx/超时/解码失败时 Canvas 隐藏，旧静态图可见，无未处理异常。
- [x] A5 CSP：阅读页 `media-src` 包含家庭直连 MinIO 源；`img-src` 仍不含任何 MinIO 源；`/buddy` 仍只经同源代理取图。
- [x] A6 回归：magicbook 相关测试全绿；moon-well R278 契约测试 + 离线校验全绿；ops 集成矩阵/守卫无缺口。

> A1/A3 由 dev 无头浏览器实测；A2、A4、A5 与跨页面人工场景由 2026-12-27 用户验收结论确认，相关自动化守卫通过。生产复验：首页 200、容器 healthy、tag `release-20261227-b0af9a5`、线上脚本含 30000ms，家庭直连 MinIO 对象 200 `image/webp`。
