# 得到静态站生成器

把 Halo 里挂在「得到」分类下的课程文章构建成可独立部署的静态站。产物默认输出到
`dist/dedao/`，可直接上传到支持静态文件的主机，并用 `dedao.haoshenqi.top` 作为站点域名。

```bash
../../.venv/bin/python generate.py
../../.venv/bin/python generate.py --output /tmp/dedao-site --limit 20
python3 -m http.server 8080 --directory dist/dedao
```

生成器只读取 Halo 公开内容 API。正文中的远程图片保留原 URL；课程 MP3 保留原站
MinIO 的地址，不在构建时下载音频。`manifest.json` 与内嵌搜索索引由构建器生成，
页面无运行时 API 依赖。
