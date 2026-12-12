状态: 已上线（2026-12-12）

# R299 得到博客静态站生成器

## 目标

把 Halo `de-dao` 分类下的课程文章生成可独立部署的静态站，目标域名为
`https://dedao.haoshenqi.top`。产物保留课程 MP3，不依赖登录、数据库或 Halo 运行时 API。

## 现场事实源

- Halo 列表：`GET /apis/api.content.halo.run/v1alpha1/posts`，公开可读，一次分页拉全量。
- Halo 分类：`GET /apis/api.content.halo.run/v1alpha1/categories`。
- 文章正文：`GET /apis/api.content.halo.run/v1alpha1/posts/{metadata.name}`，使用 `content.raw`。
- 音频规则来自原站主题脚本：`https://minio.haoshenqi.top/dedao-mp3/{子系列}/{标题}.mp3`。
- 原站文章 JSON 无音频字段；构建器必须按上述规则静态拼接，并在浏览器中给失败态。

## 实现边界

- 新增 `tools/static-site/`，不接入 Flask、不改动 `cps/` 路由、模板、数据库和部署链。
- 只读公开 Halo API；默认输出 `dist/dedao/`，支持 `--output`、`--limit`、`--refresh` 与缓存。
- Markdown 用 `markdown` 扩展渲染；产物自带 CSS/JS，正文远程图片保留 Halo/MinIO 原链接。
- 静态站提供首页、五个子系列页、537 篇详情、内嵌搜索、404 与 `manifest.json`。
- 首页信息架构收敛为课程库 + 最近 8 讲；全量目录进入各系列页。视觉采用米白阅读室基调、
  衬线标题、去卡片化目录与 sticky 播放器，避免首页被 500+ 文章压垮。
- 排序按 Halo 子系列目录序号；「加餐/答疑」跟随正文序号；`【...】`放系列末尾；
  `2600`/`2601` 是已确认的熊逸书院插入位，`6001` 是新课后记。
- 音频不下载、不转码；缺少上游 MP3 时页面仍可读，播放器显示失败提示。

## 测试与验收

- 单元测试覆盖音频 URL 编码、Halo 目录序号排序、详情文件契约和系列页相对链接。
- 全量构建断言 537 篇产物、5 个系列页与 `manifest.json` 条目一致。
- Chrome headless 加载首页并断言列表渲染；MP3 用 HTTP `HEAD` 抽验。
- 上游 MP3 缺失属内容事实，不阻塞静态页构建；验收记录缺失样例数量与提示行为。

## 部署

1. 在 `tools/static-site/` 执行生成，得到 `dist/dedao/`。
2. 将目录整体上传到静态托管路径。
3. 在 Traefik / app-manager 上把 `dedao.haoshenqi.top` 指到该静态目录。
4. 验证 HTTPS、首页、任一详情页和 MP3 播放。

## 2026-12-12 样式路径修复

`posts/` 下的系列页与详情页位于子目录，CSS、站点入口和搜索链接必须使用 `../`。
原 `_head` 仅根据 `body_class` 推断，系列页未传 `post`，因此三处链接错误生成 `./`。
修复改为 `_head(..., base_path)` 显式传基准路径：系列页与详情页统一 `../`，
首页、搜索、404 保持 `./`；新增系列页与详情页资源路径回归测试。
