# 逐任务数据字典

`results_master.csv`合并40个最终采用运行的生成、完成度评测、配对资格与图片路径，是绘图和论文表格的便捷入口。`generation_attempts.csv`保留45次尝试，用于检查系统故障恢复，不应与主表混用分母。

| 字段 | 含义 |
|---|---|
| pair_id / condition | 20个固定组合任务；0shot或2shot |
| source_a / source_b / target_prompt | 公开示例标识与冻结的组合目标 |
| attempt | 最新采用尝试；5个系统异常任务采用attempt-02 |
| finalized / accepted / stop_reason | 导出、实验机械验收及停止原因；均非人工语义质量 |
| turns / max_turns | 模型决策次数与上限；pair-001为200，其余100 |
| validations / elapsed_seconds | 验证次数与运行耗时 |
| selected_run_known_cost_usd | 采用运行的已知估算费用，不含故障旧尝试，也不是完整账单 |
| vqa_scored / flat_vqa / gated_vqa | 是否具有最终作品评分、原始yes比例、按实体/属性/关系依赖门控后的比例 |
| all_requirements_met | 问题图全部满足；无最终作品为空，不能误作已完成 |
| paired_eligible | 同任务双方均有最终作品，进入17组匿名比较 |
| align_few_shot_vote_share / design_few_shot_vote_share | 每组two-shot两票胜出比例，值0、0.5或1；在同pair两条件行重复，统计时须按pair去重，不能把40行平均 |
| receipt_path / hero_path / three_views_path | 仓库根目录相对路径；缺少最终作品时图片路径为空 |

缺失VQA表示没有最终作品，不是评委回答no。需要全任务严格完成率时，以每条件20为分母；比较视觉评分则使用双方同一17组，或明确说明可用作品分母差异。

原始的JSON内部保留历史绝对路径以维持原始证据，使用上面的相对路径和`archive_members.csv`定位文件。完整模型输入包含累计历史；不要把每轮request.messages重复拼接。评测代码、调用轨迹和评分输入图见README与ARCHIVES。
