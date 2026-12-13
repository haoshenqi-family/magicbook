# R299 静态站验收标准

1. 构建器能读取 Halo 公开 API 并过滤 `de-dao` 子分类。
2. 每篇公开文章生成唯一详情页，正文、原文链接与课程音频入口存在。
3. 音频地址精确使用 `{audio_base}/{子系列}/{标题}.mp3`，中文、空格与标点正确编码。
4. 首页展示全部子系列与数量，并只保留最近 8 讲；系列页链接在同一目录内可达。
5. 搜索只读内嵌索引，无需后端或 Halo API。
6. 全量构建包含 537 篇文章与 5 个子系列。
7. 构建器单元测试、Python 编译与 JS 语法检查全部通过。
8. MP3 抽验返回 `200 audio/mpeg`；已知缺失项页面展示可读失败提示。

## 2026-12-12 验收记录

1. 通过：`tools/static-site/tests/test_generate.py` 6 passed。
2. 通过：全量构建 537 篇详情、5 个系列页、545 个 HTML；`posts/` 下错误
   `./assets/site.css` 引用为 0。
3. 通过：线上 `/posts/series-category-qowzw0ne.html` 与详情页均 200，
   CSS 路径为 `../assets/site.css`；线上 CSS SHA-256
   `d1a7a2c441d0b4423642c1d98c1af81328740267171e0d2cdc1a6bafb346ee78` 与源资产一致。
4. 通过：详情页音频 HTTP HEAD 返回 `200 audio/mpeg`。
5. 部署证据：Server 2 `/app/static-sites/dedao/html/posts/` 共 542 个 HTML，
   0 个缺少修复后的 CSS 链接；修复 commit `c8e8095c`。
