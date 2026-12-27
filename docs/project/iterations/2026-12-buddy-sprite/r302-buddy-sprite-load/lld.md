# R302 · 修复 Buddy 动画皮肤在 dev 加载超时回退静态图

状态：**已完成（2026-12-27；开发 `e5659741`，release merge `b0af9a5b`，生产 tag `release-20261227-b0af9a5`）**
性质：缺陷修复，挂靠 R301；不改 `sprite` 数据契约，不改伙伴业务。

## 1. 现象

用户 dev 验收 `/buddy` 报「没有发现有变化」：4 个带 `sprite` 的伙伴卡片与右下角
悬浮 Buddy 仍显示旧静态图。接口 `GET /ajax/buddy/catalog` 已返回 `sprite` 元数据，
`/ajax/buddy/image` 对 atlas 也返回 200 `image/webp`，但浏览器没有接管动画。

## 2. 根因

1. moon-well Nacos `minio.public-url` 当时指向 `https://minio.haoshenqi.top`（经阿里云
   服务器反代），从 fnOS 容器取 1.75MB atlas 单张约 3.4s；直连
   `https://minio.home.haoshenqi.top:47888` 实测约 0.1s，从开发机约 0.67s。
2. magicbook `/ajax/buddy/image` 在 Tornado 单事件循环里同步 `requests.get(source)`，
   `/buddy` 首屏同时拉 9 张静态图 + 4 张 atlas（约 7.1MB），sprite 响应到浏览器约 26s。
3. `buddy-sprite.js` 默认 12s 加载超时到点后调用 `fail()`，永久隐藏 canvas 并回退
   静态图，晚到的 atlas 不再接管。
4. 图片代理没有 `Cache-Control`，重复访问/FAB 与花名册会重新下载整张 atlas。

## 3. 修法

- **入口切换（运维配置）**：Nacos `moon-well.yaml` 的 `minio.public-url` 改为
  `https://minio.home.haoshenqi.top:47888`（家庭直连，绕过阿里云反代）。该配置由
  `MinioEndpointProperties` 热绑定，`BuddyService` / `TedAudioService` /
  `LearningParagraphResolver` 同步切换。
- **magicbook 放行**：`cps/web.py::MINIO_PUBLIC_ORIGINS` 与
  `cps/routes/buddy.py::_BUDDY_IMAGE_HOSTS` 增补家庭直连源（旧三源并列保留，先部署
  再翻 Nacos）；`img-src` 仍不放宽到 MinIO（buddy 走同源代理）。
- **代理取字节**：校验公网 `src` 白名单后，优先用 `MINIO_ENDPOINT` 内网直取对象
  （`http://192.168.31.9:9000/magicbook/buddy/...`），避免公网回环；响应
  `Cache-Control: private, max-age=86400`（对象名带内容哈希）。
- **前端超时**：`buddy-sprite.js` 默认 `timeoutMs` 12000 → 30000，弱网仍能接管；
  失败语义不变（静默回退静态图）。
- **资源瘦身（moon-well R278）**：4 个 atlas 重编码为 WebP quality=85（1536×1872
  布局不变，约 7.1MB → 2.1MB），换内容哈希对象 key；seed / 来源台账同步（见
  moon-well R278）。

## 4. 发布顺序

1. magicbook：先部署白名单/CSP/代理/超时改动（旧源仍可用）。
2. moon-well R278：部署新对象 key，`BuddyDefinitionService` 启动播种刷新
   `buddy_def`。
3. 运维：写 Nacos `minio.public-url = https://minio.home.haoshenqi.top:47888`，回读校验。
4. dev 真机：复验 `/buddy` 卡片与 FAB 动画。

## 5. 验证

- 本地：`tests/test_buddy_page.py`、`test_buddy_sprite_r301.py`、`test_csp_media.py`、
  `test_brand_consistency.py`、`test_buddy_animations_r244.py`、`test_mail_ui_r243.py`、
  `test_onboarding_tour.py` 共 **90 passed**；`buddy-sprite.js/buddy.js/ai_chat.js`
  `node --check` 通过；ops guard 三向对账缺口 0。
- dev 无头浏览器实测：`/buddy` 9 张卡中 4 个 sprite stage 全部 ready，4 个 Canvas 非空且相隔 450ms 的帧内容不同；对应静态 `<img>` 已隐藏，无 JS pageerror / console error。catalog 四个 `sprite.url` 均指向 `https://minio.home.haoshenqi.top:47888/...`，图片代理返回 200 `image/webp` 且带 `Cache-Control: private, max-age=86400`。
- 2026-12-27 用户确认 dev 验收通过。生产发布后复验：magicbook 首页 200、容器 healthy、镜像 label `house.build-sha=b0af9a5b…`、正式 tag `release-20261227-b0af9a5`、线上 `buddy-sprite.js` 含 30000ms 超时；MinIO 家庭直连对象返回 200 `image/webp`。

## 6. 回滚

- magicbook：revert 本修复提交；Nacos 改回旧 `minio.public-url` 即可恢复旧入口。
- moon-well：旧 4 个对象仍保留在 MinIO，revert R278 seed 即回退到旧 key。
- 任何一步失败时静态头像与伙伴业务不受影响；不存在数据库结构变更。
