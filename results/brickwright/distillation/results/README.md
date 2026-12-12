# 结果文件与统计口径

| 文件 | 内容 | 行数 / 分母 |
|---|---|---:|
| [final_test.csv](final_test.csv) | 最终 SFT 模型的逐作品测试 | 10 |
| [paired_runs.csv](paired_runs.csv) | 原模型与最终 SFT 的逐次验证运行 | 18（每模型 9） |
| [paired_comparison.csv](paired_comparison.csv) | 同作品、同种子的配对结果 | 9 对 |
| [summary.json](summary.json) | 与原始汇总一致的核心统计 | 3 个评测组 |
| [training_metrics.csv](training_metrics.csv) | 原始训练更新日志 | 257 次更新 |

## 主测试

最终模型完成 0/10，连续重复终止 9/10，模型自行停止但验证失败 1/10，基础设施异常 0/10。`model_stopped` 不等于成功；唯一自行停止的作品 sample-0102 存在碰撞与连接验证失败。

实际重复调用片段见 [学生失败示例](../examples/student_loop/README.md)。

## 配对诊断

原始模型与最终 SFT 均完成 0/9，重复终止分别为 7/9 和 6/9；达到 30 轮上限分别为 2/9 和 3/9。2 对从重复终止变为达到轮数上限，1 对相反。不能将“没有触发重复终止”直接解释为任务推进或成功，也不能从这 3 个作品推断总体提升。

## 字段说明

- `finalized`：成功完成框架的验证与导出。
- `stop_reason`：`repeated_action`、`max_turns` 或 `model_stopped`；保留原始枚举。
- `infrastructure_error`：运行基础设施异常；工具返回错误另有记录，不能因为此列为 false 就宣称工具没有报错。
- `repeated_rounds`：原程序的重复轮次计数，可能包含多段重复；不等同于最终连续重复次数，不用于重新计算循环终止率。
- `source_record`：相对于原 `harness_project` 的归档路径，用于取回完整记录，不是本交付中的文件链接。
- `elapsed_seconds`：原始运行耗时，混合排队、生成与工具执行，并非纯推理吞吐；没有用它宣称性能加速。

训练 CSV 保留原始分组标签，便于审计。主报告采用统一训练过程展示；loss 是当前 completion 的训练损失，不是任务完成率。缺失的早期学习率、梯度范数保持为空，不填造数据。

