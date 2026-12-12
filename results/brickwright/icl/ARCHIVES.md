# 大文件与原始档案

以下 ZIP 是实验的外部归档，未随仓库发布。只有持有原始 ZIP 的用户才需要恢复步骤。复现图 8 和表 5 无需 ZIP。

| ZIP | 内容 |
|---|---|
| `generation_pair-001.zip` … `generation_pair-020.zip` | 每组两个条件的全部尝试，包含完整请求/回复、reasoning（若返回）、工具参数/反馈、每步代码、验证、过程图片、3D输出、异常、日志与回执；5个故障旧尝试保留 |
| `evaluation_calls_part-01.zip` … `part-04.zip` | 每5组的全部问题图生成、展示相机选择、八视角VQA和匿名评审请求/回复/使用量/失败回复；含原始图片data URL |
| `evaluation_renders_part-01.zip` … `part-04.zip` | 评委实际看到的八视角、四视角拼图、导出的原始GLB和所有出图版本，包括未居中原图 |
| `source_validation_part-01.zip` … `part-05.zip` | 40个公开示例的本地验证与渲染记录 |
| `evaluation_and_run_metadata.zip` | 评测与调度元数据、完整统计文件、原始本地运行文档和日志 |
| `bricklayer_runtime_assets.zip` | 原始SDK附带的较大连接/几何/分类数据和碰撞网格，连同代码中NOTICE解释其来源 |
| `high_resolution_images.zip` | 37件作品的白底高清展示图、正侧上三视图与独立视图，适合论文挑图 |

准确数量、字节数、SHA256见`archive_manifest.json`；本仓库仅保留 ZIP 级别的校验清单。ZIP内部保留相对项目根目录的原始布局，未改写原始轨迹内容。

## 校验与恢复

```bash
python tools/verify_bundle.py --root . --archive-dir ../raw_archives
python tools/restore_archives.py --archive-dir ../raw_archives --kind generation --output ../experiment1_raw
python tools/restore_archives.py --archive-dir ../raw_archives --kind evaluation --output ../experiment1_raw
```

可选kind：`all`、`generation`、`evaluation`、`validation`、`sdk`。文件不会覆盖不同内容的已有文件。SDK资产恢复到当前仓库根目录：

`high_resolution_images.zip`是独立的展示图包，内部直接按pair/condition排列，可自行解压；上述原始档案恢复工具跳过它，避免将不同布局混入工作副本根目录。

```bash
python tools/restore_archives.py --archive-dir ../raw_archives --kind sdk --output .
```

轨迹说明：每次请求包含累计历史，不要把所有`request.json`里的messages直接拼接，否则会重复历史。`messages.jsonl`可能省略图像负载，完整多模态证据以请求JSON和`assets/images/`为准。每个pair和condition的不同attempt必须保留关联，不能把系统故障重试当成不同任务或按结果挑选模型样本。
