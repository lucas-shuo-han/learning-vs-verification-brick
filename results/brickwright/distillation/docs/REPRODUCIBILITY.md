# 实验设置与复现入口

## 环境与分工

原实验在本地 Windows 编辑代码并执行 Brickwright agent 与工具，远程 Linux 的单张 NVIDIA A800 80GB 执行训练和模型推理。评测时本地渲染的图片随请求发送到远程模型；结果 CSV 的耗时包含这种分工的开销。

训练环境记录：PyTorch `2.7.0+cu118`、Transformers `5.21.0`、PEFT `0.21.0`、Accelerate `1.15.0`、safetensors `0.8.0`、flash-linear-attention `0.6.0`。完整已保存依赖见 [requirements](../code/remote_project/requirements-qwen35.txt)。PyTorch/CUDA 需按目标服务器匹配安装；该 requirements 文件不负责安装 PyTorch。`causal-conv1d` 是可选加速项，对应 wheel 强绑定 Python / CUDA / PyTorch ABI，不应直接跨环境套用。

上游 Brickwright 源文件哈希见 [brickwright_source_hashes.json](../provenance/brickwright_source_hashes.json)。本目录没有复制整个 Brickwright/Bricklayer 与 LDraw 资源，需要按原项目另行提供。

## 教师数据 → SFT

| 步骤 | 原始脚本 |
|---|---|
| 教师运行、请求与环境归档 | `code/brickwright-brickgpt/run_experiment.py`、`archive.py` |
| 成功轨迹导出、按作品划分、去除教师 reasoning | `code/remote_project/prepare_sft_data.py` |
| 传输打包 | `code/remote_project/prepare_transfer.py` |
| 视觉特征缓存 | `code/remote_project/cache_vision_features.py` |
| Qwen 模板与 token 缓存 | `code/remote_project/prepare_token_cache.py`、`prepare_token_cache_fast.py` |
| 训练集选择 | `code/remote_project/select_curriculum.py` |
| LoRA 与缓存特征上的训练 | `code/remote_project/train_lora.py`、`train_epoch_2b.py`、`train_curriculum_2b.py` |

本次设置见 [sft.json](../configs/sft.json)，LoRA target module 等具体配置见 [adapter_config.json](../configs/adapter_config.json)。基座为 `Qwen/Qwen3.5-2B`，记录的模型 revision 为 `15852e8c16360a2fea060d615a32b45270f8a8fc`。

配置为一轮训练；审计记录区分配置和实际完成量：最终模型对应 257 次优化器更新、4,108 条实际处理决策，选集为 4,317 条。论文若描述实际训练量，应以这些记录为准，不将配置轮数写成完整执行证明。主报告不展开中途模型的历史比较。

## 最终模型与基座评测

- 模型服务：`test_inference_server.py`。
- agent 与原始工具执行：`evaluate_local_brickwright.py`。
- 5 并发任务的隔离、派发与收集：`experiment_driver.py`。
- 动作规范化与重复终止：`experiment_logic.py`。
- 生成配置：`qwen35_generation.py`、`qwen35_sampling.py`。

复现实验时使用 [evaluation.json](../configs/evaluation.json) 的参数及 [evaluation_cases.json](../data/evaluation_cases.json) 的固定作品。每个作品、模型、种子分别保存记录；不要复用可写 build 目录。原评测关闭 thinking，最多 30 轮、每轮 4,096 新 token，温度 0.7、top-p 0.8、top-k 20，不施加 presence 或 repetition 惩罚。

成功必须经过 `finalize` 的框架验证和导出。连续 3 轮调用同样的工具及参数时终止，比较时忽略随机调用 ID 与 JSON 键顺序；第三轮回答存档，但不执行其工具。该规则是固定评测终止协议。

## 代码快照的适用范围

`code/` 是本次实验的**原始代码快照**，对应来源与哈希见 [copied_sources.json](../provenance/copied_sources.json)，并非已经改造成任意目录可运行的软件包。脚本仍包含原 Windows Conda 路径、SCNet 家目录、相邻目录和历史输出目录。

本目录仅保留数据准备、SFT 与评测范围，共用脚本已移除后续扩展接口。修改过的文件在来源清单中同时记录原始源文件哈希和当前交付哈希；本次没有重新执行训练或评测。

运行前需恢复原布局或修改相关路径：

```text
harness_project/
  brickwright/           上游框架、Bricklayer、LDraw 资源
  brickwright-brickgpt/   教师生成脚本与原始轨迹
  remote_project/        本目录 code/remote_project 中脚本及数据/缓存/输出
```

同时提供冻结 SFT 数据、基座与最终 adapter，再核对源文件哈希。原生成器的冻结 `source/` 也需恢复，见 `ARTIFACTS.md`。先在副本中检查命令行参数和路径，再运行一个独立样例，避免覆盖旧结果。

SSH 与传输沿用 `wsl ssh scnet "命令"`、`wsl rsync` 或 `wsl scp`；不依赖远程安装 Codex。若 SSH 长连接失效，需由用户恢复连接。本次交接没有触发任何 SSH 或远程进程。

## 已完成的交付核验

`scripts/verify_bundle.py` 检查所有归档文件的 SHA-256、内部 Markdown 文件链接、集合不重叠、作品与决策数、评测分母和训练日志行数。这是交付完整性核验，不代表在新环境重跑了训练或评测。
