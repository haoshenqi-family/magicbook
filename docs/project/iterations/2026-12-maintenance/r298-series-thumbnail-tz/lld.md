# R298 · 系列封面定时任务 offset-naive/offset-aware 崩溃

状态：**已部署 dev 待验收（2026-12-09）**
性质：缺陷，挂靠计划任务 M12 / 封面缩略图；无接口或数据迁移

## 1. 现象

生产 `calibre-web.log` 自 2026-11-09 起每天 04:00 报一次：

```text
TypeError: can't compare offset-naive and offset-aware datetimes
  File "/app/cps/tasks/thumbnail.py", line 281, in run
    if any(book.last_modified > thumbnail.generated_at for book in series_books):
```

`TaskGenerateSeriesThumbnails` 在第一个已有系列缩略图处异常退出，已有系列封面无法刷新，后续系列也不再扫描；单本封面任务不受影响。

## 2. 根因

- Calibre `metadata.db` 的 `book.last_modified` 读回是 **aware UTC**（实测 `tzinfo=UTC`）。
- magicbook `app.db` 的 `thumbnail.generated_at` 是 `DateTime`（无时区列），读回是 **naive UTC**。
- 单本封面路径 `thumbnail.py:144` 已用 `.replace(tzinfo=None)` 规避；系列封面路径 `thumbnail.py:281` 漏了同样处理。

这不是数据错误，而是两条路径使用了不同时间比较口径。

## 3. 修复

- 新增 `_as_utc(value)`：naive 按 UTC 解释，aware 统一转 UTC；`None` 原样返回。
- 新增 `_is_newer(value, reference)`：两侧都经 `_as_utc` 后比较。
- 单本封面与系列封面两条路径统一改用 `_is_newer`，避免再次分叉。

## 4. 边界

- 不改数据库、不迁移存量缩略图；`generated_at` 仍按 UTC 写入。
- 不改变“书更新则重刷缩略图”的产品语义，只去掉时区类型冲突。
- 系列缩略图缺失时仍走原有 `missing_resolutions` 分支生成，不依赖本次比较。

## 5. 验证

- 新增 `tests/test_thumbnail_r298.py` 3 例：aware book vs naive thumbnail 不抛错；新书触发刷新；naive 值按 UTC 解释。
- 定向回归：`tests/test_thumbnail_r298.py` + `tests/test_auth_reader_covers_r225.py` 共 12 passed。
- dev 部署：push `develop` → `build END OK (73c65b48)`，`magicbook-dev` healthy，
  镜像 label `house.build-sha=73c65b48…` 与运行态一致。
- dev 真库核对：在容器内用部署后的代码遍历 11 个系列、230 次
  `book.last_modified` × `thumbnail.generated_at` 比较；原始 `>` 比较会抛
  `TypeError` 14 次，`_is_newer` 全部正常返回，确认修复覆盖真实数据中的
  naive/aware 混用（4 个系列缩略图 `generated_at` 为 naive）。
