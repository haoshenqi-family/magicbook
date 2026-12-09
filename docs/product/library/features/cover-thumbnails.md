# 封面缩略图与系列封面（R298）

> L3 实现说明：改计划任务、封面刷新或系列封面逻辑时才需要读。

## 1. 时间口径

- Calibre `Books.last_modified` 可能读回 aware UTC。
- magicbook `Thumbnail.generated_at` 是 `DateTime` 列，SQLite/MySQL 读回为 naive UTC。
- 所有“书是否比缩略图新”的判断统一走 `cps/tasks/thumbnail.py` 的 `_is_newer`：
  naive 值按 UTC 解释，aware 值转 UTC 后比较。

不允许在单个调用点直接比较两个 datetime；单本封面与系列封面必须共用同一函数。

## 2. 计划任务

- `TaskGenerateCoverThumbnails`：逐本生成/刷新单本封面。
- `TaskGenerateSeriesThumbnails`：系列内至少 4 本书时生成系列封面；已有系列封面按
  `_is_newer(book.last_modified, thumbnail.generated_at)` 判断是否刷新。
- 缺失分辨率仍走 `missing_resolutions` 分支，不受时间比较影响。

## 3. 边界

- 不改缩略图表结构，不迁移存量行。
- 系列封面任务异常会中止整轮；因此比较函数必须对 aware/naive 混合输入稳定。
- 回归：`tests/test_thumbnail_r298.py`。
