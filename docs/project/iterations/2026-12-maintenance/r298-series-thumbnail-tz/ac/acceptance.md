# R298 验收标准

- [ ] 当 `book.last_modified` 为 aware UTC、`thumbnail.generated_at` 为 naive UTC 时，系列封面任务不抛 `TypeError`。
- [ ] 书本修改时间晚于缩略图生成时间时，系列封面被判定为需要刷新。
- [ ] 书本修改时间早于缩略图生成时间时，系列封面不刷新。
- [ ] 单本封面路径行为不变，仍能正确判断刷新。
- [ ] `TaskGenerateSeriesThumbnails` 不再因首个已有系列缩略图而整体退出。
- [ ] 无接口、数据库与配置变更。
