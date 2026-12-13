# 首轮结果审查与系统异常重跑

首轮40个任务均结束：32个 finalized，3个达到100轮，5个系统异常。

按用户授权，仅并行重跑以下5个two-shot任务，每个仍为100轮、50次验证、$2估算上限，模型、ICL示例和目标描述不变。

| 任务 | 原失败证据 | 处理 |
| --- | --- | --- |
| pair-007 / 2shot | 第53轮，序列化轨迹时 MemoryError | 新建 attempt-02 |
| pair-011 / 2shot | OpenBLAS内存分配失败，超20分钟无新请求，已标记 infrastructure_failure | 新建 attempt-02 |
| pair-013 / 2shot | 第7轮，创建子进程失败 WinError 1450（系统资源不足） | 新建 attempt-02 |
| pair-014 / 2shot | OpenBLAS内存分配失败，已标记 infrastructure_failure | 新建 attempt-02 |
| pair-015 / 2shot | OpenBLAS内存分配失败，已标记 infrastructure_failure | 新建 attempt-02 |

zero-shot 的 pair-004、pair-007、pair-012 均达到100轮，不重跑。它们保留过程图，不能标为最终导出图。任何模型产生的 finalize/验证未通过结果也不触发重跑。

原有请求、回复、工具状态、代码、图片和回执全部保留，不覆盖，也不通过成功与否筛选重采样。重跑使用新的尝试目录；看板展示最新尝试，并提供旧回执入口。汇总费用包含各次已知费用；早期被终止的OpenBLAS任务缺少费用统计，不应把该费用小计当作完整账单。

为避免资源过度申请，启动前将 OPENBLAS_NUM_THREADS、OMP_NUM_THREADS、MKL_NUM_THREADS、NUMEXPR_NUM_THREADS 均设为1，GPU渲染继续共用原有串行锁。

运行清单与状态：`retry_batch.json`；调度日志：`retry_batch.log`。每个新尝试的轨迹、图片和最终回执保存在原任务目录的 `attempt-02/` 下。若重跑达到轮数上限或模型检查失败，保留为结果，不自动重试。
