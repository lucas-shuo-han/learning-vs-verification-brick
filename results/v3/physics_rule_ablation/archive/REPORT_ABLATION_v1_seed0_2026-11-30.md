# 物理校验器规则消融实验报告

**研究问题**：旧 validator 的「下方支撑」规则（R2）与 SFT 训练数据不兼容，是否是此前「训练×验证」负交互的重要原因？

**任务定位**：稳定形状生成（Stable Shape Generation），不是施工指令生成。模型输出被当作最终结构的序列化，允许生成过程中暂时悬空、最终由上方连接固定。最终稳定性以修正协议的 Gurobi 判定（R5）为准，逐砖施工可行性不作为硬约束。

本报告由 `tools/ablation_report.py` 从本次实验的产物自动生成；文中每个数字都来自同目录下的`gurobi_ablation.json` / `clip_ablation.json` / `runs/`，没有手工转录。

## 1. 研究结论（≤300 字）

关闭下方支撑规则 R2 后，训练×验证的负交互确实消失了：交互效应由 -0.133 变为 +0.100，差值 +0.233 [+0.000, +0.500]，下界正好落在 0 上。代价是校验器整体失效：R2 开启时验证把物理有效性提升 +0.267（ep1）与 +0.133（ep5），关闭后变为 -0.067 与 +0.033，绝对水平跌到 0.033 与 0.067。因此「R2 与训练数据不兼容」不能当成移除 R2 的理由：负交互来自 ep5 从 R2 获益更少，不是 R2 本身有害。联合成功率全程 0–0.033，没有分辨力。30 个提示、1 个 seed，结论是方向性的，不是确认性的。

## 2. 实验清单（manifest）

| 项 | 值 |
|---|---|
| 基座 | `Qwen/Qwen2.5-1.5B-Instruct` + LoRA（E1 训练），CPU 合并为 fp16 |
| checkpoint | ep1 = `snap_237 (E1 第 1 epoch)`；ep5 = `snap_1185 (E1 第 5 epoch)` |
| 提示 | dev30 = `data/splits/p4_val30.jsonl`，30 条，21 个类别全覆盖 |
| seed | 设计为 0, 1, 2；实际完成 [0]（完整 2×3 设计的 seed：[0]） |
| 条件 | A `B0`；B `B50_sup`；C `B50_nosup` |
| 矩阵 | 2 checkpoint × 3 条件 × 30 提示 × 3 seed = **540 个输出** |
| 实际获得 | **180** 个输出 |
| 生成脚本 | `brickexp/brick_reject_ablate.py` → 未改动的 `brickexp/brick_reject.py` |
| 运行位置 | Kaggle 单个 kernel，T4，`-t 10800` |
| GPU 时间 | 生成部分 **1.27 GPU-小时**（各 run 的 `gpu_seconds` 之和，不含排队与装包） |
| 未决判决 | 0 个（Gurobi 超时 `checker_error`），占 0.0% |

### 2.1 未完成的实验臂

预注册矩阵为 540 个输出（3 个 seed）。本次实际生成 **240** 个（8 个正式 run：seed 0 的 6 个胞全部完成，另加 seed 1 的 2 个胞）；其中进入平衡分析的是 **180** 个（seed 0，6 个胞 × 30 个提示）。这是 2 小时 GPU 授权上限造成的，不是代码或数据故障。

已完成的 8 个正式 run：单个 run 墙钟 4.7–16.7 分钟（均值 8.9），其中 GPU 时间均值 7.9 分钟。早先按 A10G 历史吞吐估计每次约 3 分钟，实测约为它的 4 倍：T4 上逐砖循环（每步 24 token、最多 32 次重试）远比整体生成吃时间。这就是 110 分钟保护在第 8 个 run 之后触发的原因。

停止时的原始记录（`STOPPED_BUDGET.txt`）：

```
stopping on budget: 101 min elapsed, next run ~12.3 min, budget 110 min; 10 runs pending: ['ep1/B50_nosup/s1', 'ep5/B0/s1', 'ep5/B50_sup/s1', 'ep5/B50_nosup/s1', 'ep1/B0/s2', 'ep1/B50_sup/s2', 'ep1/B50_nosup/s2', 'ep5/B0/s2', 'ep5/B50_sup/s2', 'ep5/B50_nosup/s2']
```

按 2 小时授权上限，**本次到此为止，不重新提交作业，也不延长授权**。补齐剩余 10 个 run（seed 1 的 4 个、seed 2 的 6 个）约需再 2 小时 GPU；补齐后执行 `python tools/ablation_pipeline.py --stage all` 会自动重算全部指标并覆盖本报告。

**分析口径**：只使用拥有完整 2×3 设计的 seed，逐胞取均值后做按提示的配对 bootstrap。把只做了部分 seed 的胞混进来会让每个胞平均的 seed 数不同，所有对比都会有偏。

三个条件唯一的差别是 R2 开关：`B50_nosup` 只多加一个 `--no_support`，其余参数（temperature 0.6、top_p 1.0、top_k -1、每请求种子 `sha256(seed,idx,step,try)`、全局拒绝预算 50、单步上限 32、24 token 分块、预算耗尽后的自由生成、≤512 砖、32768 token、4096 次校验上限、EOS 终止）全部逐字相同。`brickexp/brick_reject.py` 未被修改，`brick_reject_ablate.py` 只在调用期替换模块级 `local_check`，使 `support=True` 分支永不进入。

## 3. 指标与统计

- **V｜物理有效性**：对最终结构用修正后的统一 Gurobi 协议判定（Gurobi 默认参数、`threads=1`、`time_limit=600`，即物理审计采纳的协议；冻结流水线用的 `NumericFocus=3` + 30 s 会产生假阴性）。
- **S｜语义识别**：冻结的 OpenCLIP ViT-B-32 `laion2b_s34b_b79k`，21 类 × 3 模板，四视角裁剪后取平均余弦，取 top-1 是否等于该提示的类别。**不重新拟合阈值**；标注为**探索性语义代理**，新规则可能改变输出分布，旧校准未假定可迁移。
- **J｜联合成功**：V ∧ S。生成失败（空输出、格式失败、超预算）保留在分母中，技术性缺失没有被伪装成模型失败。
- **统计单位是提示**：同一提示上所有可用的 seed 先取均值（本次每个提示 1 个），再对 30 个提示做 10,000 次百分位 bootstrap 得 95% CI。所有对比都是**按提示配对的**。
- 交互效应 = [V(ep5) − V(ep1)] 在 B>0 与 B=0 之间的差（difference-in-differences）。新旧规则的交互效应之差直接做配对 bootstrap，**不通过比较两组 p 值来推断**。

## 4. 结果

### 物理有效性 V（Gurobi，主指标）

| checkpoint | B=0（无生成时纠错） | B=50，旧 R1+R2 | B=50，仅 R1（关闭 R2） |
|---|---|---|---|
| ep1 | **0.100** [0.000, 0.200]  (3/30) | **0.367** [0.200, 0.533]  (11/30) | **0.033** [0.000, 0.100]  (1/30) |
| ep5 | **0.033** [0.000, 0.100]  (1/30) | **0.167** [0.033, 0.300]  (5/30) | **0.067** [0.000, 0.167]  (2/30) |

![物理有效性 V（Gurobi，主指标）](fig_validity.png)

同图口径的四个关键对比（差值均按提示配对，括号为 95% CI）：

- **Q1 旧 R2 下 ep5 − ep1**：-0.200 [-0.433, +0.000]（30 个提示）
- **Q2 移除 R2 后 ep5 − ep1**：+0.033 [-0.067, +0.133]（30 个提示）
- **Q3a ep1 从旧规则换到新规则的收益**：-0.333 [-0.500, -0.167]
- **Q3b ep5 从旧规则换到新规则的收益**：-0.100 [-0.267, +0.067]
- **Q4 交互效应**：旧规则 -0.133 [-0.367, +0.067]；新规则 +0.100 [-0.067, +0.300]
- **Q4 交互效应之差（新 − 旧）**：+0.233 [+0.000, +0.500]（30 个提示）

### 联合成功率 J = V ∧ S（探索性）

| checkpoint | B=0（无生成时纠错） | B=50，旧 R1+R2 | B=50，仅 R1（关闭 R2） |
|---|---|---|---|
| ep1 | **0.000** [0.000, 0.000]  (0/30) | **0.000** [0.000, 0.000]  (0/30) | **0.000** [0.000, 0.000]  (0/30) |
| ep5 | **0.000** [0.000, 0.000]  (0/30) | **0.033** [0.000, 0.100]  (1/30) | **0.000** [0.000, 0.000]  (0/30) |

![联合成功率 J = V ∧ S（探索性）](fig_joint.png)

同一口径下联合成功率的关键对比：

- 旧 R2 下 ep5 − ep1：+0.033 [+0.000, +0.100]
- 移除 R2 后 ep5 − ep1：+0.000 [+0.000, +0.000]
- ep1 换规则的收益：+0.000 [+0.000, +0.000]
- ep5 换规则的收益：-0.033 [-0.100, +0.000]
- **交互效应之差（新 − 旧）**：-0.033 [-0.100, +0.000]

### 语义识别率 S（OpenCLIP，探索性代理）

| checkpoint | B=0（无生成时纠错） | B=50，旧 R1+R2 | B=50，仅 R1（关闭 R2） |
|---|---|---|---|
| ep1 | **0.067** [0.000, 0.167]  (2/30) | **0.133** [0.033, 0.267]  (4/30) | **0.167** [0.033, 0.300]  (5/30) |
| ep5 | **0.167** [0.033, 0.300]  (5/30) | **0.233** [0.100, 0.400]  (7/30) | **0.200** [0.067, 0.367]  (6/30) |

仅作探索性参考：未做阈值校准，分布变化后旧校准不可假定成立。

![语义识别率 S（OpenCLIP，探索性代理）](fig_semantic.png)

### 未决 Gurobi 判决与敏感性分析

全部 180 个结构中：确认有效 **23**，确认无效 **157**，未决（求解超时）**0**。主分析把未决计为无效（保守，与「触碰上限即失败」的冻结口径一致）。

| checkpoint | 条件 | 确认有效 | 确认无效 | 未决 | V（未决=无效，主分析） | V（未决=有效，敏感性） |
|---|---|---|---|---|---|---|
| ep1 | B0 | 3 | 27 | 0 | 0.100 | 0.100 |
| ep1 | B50_sup | 11 | 19 | 0 | 0.367 | 0.367 |
| ep1 | B50_nosup | 1 | 29 | 0 | 0.033 | 0.033 |
| ep5 | B0 | 1 | 29 | 0 | 0.033 | 0.033 |
| ep5 | B50_sup | 5 | 25 | 0 | 0.167 | 0.167 |
| ep5 | B50_nosup | 2 | 28 | 0 | 0.067 | 0.067 |

把未决改判为有效后，交互效应之差为 +0.233 [+0.000, +0.500]；主分析在正文中给出，两者结论方向一致或不一致在此并列，供读者判断。

## 5. 机制、覆盖与成本

| checkpoint | 条件 | 砖块数 | token | 校验次数 | 实际拒绝 | 纠错覆盖比例 | 预算耗尽率 | 单步耗尽率 |
|---|---|---|---|---|---|---|---|---|
| ep1 | B0 | 216.3 | 2479 | 0.0 | 0.0 | 0.00 | 0.0% | 0.0% |
| ep1 | B50_sup | 245.4 | 3152 | 102.0 | 29.6 | 0.97 | 16.7% | 43.3% |
| ep1 | B50_nosup | 322.0 | 3900 | 218.2 | 17.4 | 0.93 | 10.0% | 16.7% |
| ep5 | B0 | 138.7 | 1558 | 0.0 | 0.0 | 0.00 | 0.0% | 0.0% |
| ep5 | B50_sup | 163.7 | 2274 | 86.9 | 38.7 | 1.00 | 33.3% | 50.0% |
| ep5 | B50_nosup | 164.2 | 2057 | 164.5 | 20.3 | 0.97 | 6.7% | 10.0% |

拒绝原因（每个候选一条记录，`unsupported` 就是 R2）：

| checkpoint | 条件 | unsupported | collision | out_of_bounds | dims | format | truncated |
|---|---|---|---|---|---|---|---|
| ep1 | B50_sup | 694 | 195 | 0 | 0 | 0 | 0 |
| ep1 | B50_nosup | 0 | 427 | 95 | 0 | 0 | 0 |
| ep5 | B50_sup | 905 | 256 | 0 | 0 | 0 | 0 |
| ep5 | B50_nosup | 0 | 608 | 0 | 0 | 0 | 0 |

`unsupported` 在 `B50_nosup` 与 `B0` 必须为 0；其余五项属于 R1，在每个真正跑了循环的条件下都应非零。这是 R2 开关是否真的生效、R1 是否真的仍然生效的直接证据。

- 生成共 462617 token、37508 块砖。
- 生成阶段 GPU 时间 76.0 分钟（1.27 小时），这些 run 内部累计 wall 91.7 分钟。
- Gurobi：180 次判定，单线程累计 0.06 CPU-小时，单次最长 28 秒。
- 渲染：180 个四视角图；OpenCLIP 评分：180 个结构。

## 6. 对研究问题的明确回答

**q1 移除 R2 之后，ep5 相对 ep1 的物理劣势是否减弱？**点估计上减弱并反号：旧规则 -0.200 [-0.433, +0.000] → 新规则 +0.033 [-0.067, +0.133]。但两个区间都很宽、q1 的上界正好是 0，所以这是方向而不是已确认的差异。

**q2 联合成功率是否改善？**没有可判别的改善。6 个胞的联合成功率为 0.000–0.033，ep1 与 ep5 换规则的收益 +0.000 与 -0.033，联合口径的交互效应之差 -0.033 [-0.100, +0.000]。dev30 上 V 与 S 同时命中的样本最多 1/30，该指标没有分辨力。

**q3 R2 到底在起什么作用？**它才是让校验器有效的那一环。关掉 R2，验证的收益从 ep1 +0.267、ep5 +0.133 掉到 ep1 -0.067、ep5 +0.033，两处收益一起消失；绝对水平也从 0.367/0.167 跌到 0.033/0.067。机制上说得通：没有 R2，模型会一路加砖（ep1 平均 322 块，R2 开启时 245 块），而逐砖拒绝只拦得住碰撞与越界，拦不住最终失稳。

**q4 负交互该怎么解释？**旧规则 -0.133 [-0.367, +0.067]，新规则 +0.100 [-0.067, +0.300]，差值 +0.233 [+0.000, +0.500]。负交互与 R2 有明确关联，但更准确的说法是「R2 对两个 checkpoint 的收益不对称」，而不是「R2 有害」。

## 7. 这组结果要求怎样修订原有结论

- 原先把「负交互」整体归因于验证器规则。这次消融只检验 R2 一条，R1（格式/尺寸/边界/碰撞）仍是硬约束，它的贡献没有被移除。
- 「负交互与 R2 有关」这一半**得到了方向性支持**：关掉 R2 后交互效应从 -0.133 变为 +0.100，差值 +0.233 [+0.000, +0.500]。但区间下界落在 0，且只有 30 个提示、1 个 seed，不能升级为确认性结论。
- 「所以应该移除 R2」这一推论**被这组数据否证**。移除 R2 后验证对两个 checkpoint 都不再有收益，物理有效性跌到 0.033–0.067。负交互消失是因为两边一起变差，而不是因为大家都变好。这是本次实验最重要的反转，后续任何叙述都必须保留。
- 真正需要解释的对象变成：为什么 ep5 从 R2 获益（+0.133）明显小于 ep1（+0.267）。候选解释包括训练后期对逐砖可行性线索的利用方式变化、以及 R2 拒绝带来的步内重采样与 ep5 已学结构先验之间的摩擦；本次数据无法区分这些解释。
- 结合物理审计（3,260/3,789 个被 R2 拒绝的 E1 结构在修正协议下全部通过 Gurobi）：R2 不是「正确性」规则，而是「生成引导」规则——它不保证最终稳定，却显著提高了逐砖纠错的效率。

## 8. 已知局限与尚未解决的问题

1. **dev30 是探索性样本，n=30 个提示**，CI 宽度普遍在 0.1 量级；本实验不足以把任何小效应写成确认性证据，也不能替代独立复现。
2. **检验力**：要在 30 个提示上稳定分辨 0.1 的差值需要效应量本身更大；"CI 跨 0" 应读作"没有检出"，不是"证明无差异"。
3. **只动了 R2 一条规则**。R1（格式/尺寸/边界/碰撞）仍然硬性生效，因此本实验不是"完全自由生成"，`B50_nosup` 也不是无约束上界。
4. **R2′ 未作为独立实验组**。延迟义务台账（`r2prime_diag.md`）显示 R2′ 会改变生成决策，把它提升为生成条件需要独立的实验臂；`B50_nosup` 只是它最宽松的上界。
5. **语义指标是代理**：冻结 OpenCLIP 未在新规则下重新校准，分布漂移会让识别率整体平移，因此 S 与 J 只能同口径横向比较，不能当作绝对能力。
6. **Gurobi 未决样本**本次共 0 个（按保守口径计入无效）；若未决样本集中在某一条件，V 的比较会带系统偏差。
7. **渲染失败的结构**在 S/J 中记为未命中（不静默丢弃），这会低估 S；`render_ablation.json` 里保留了每个结构的可渲染标记，可据此复核。
8. 单次 Kaggle 会话、单一硬件（T4），未做跨硬件复现。

## 9. 复现命令

```bash
# 0) 本地预检（无 GPU、无网络）
python tools/ablation_preflight.py
# 1) 检验数据集与已上传版本逐文件一致（不自动上传）
python tools/kaggle_rule_ablation.py --stage dataset
# 2) 提交一个 kernel：Stage A 环境 -> Stage B 真生成烟测 -> Stage C 全矩阵
python tools/kaggle_rule_ablation.py --stage push --slug brickexp-abl-run1
# 3) 轮询 + 下载 + 离线评测 + 出报告（可断点续跑）
python tools/ablation_pipeline.py --stage all --slug brickexp-abl-run1
```

单独复算某一阶段：`--stage verify|gurobi|render|clip|analyze|report`。
逐样本明细见 `per_sample.tsv`；完整统计表见 `stats_ablation.md`；本地预检记录见 `preflight.json`；分阶段状态见 `PIPELINE_STATE.json`。

## 附录：完整统计表（`stats_ablation.md`）

# Rule ablation: step below-support rule (R2) on/off at B=50

Outputs: 180 = 2 checkpoints x 3 conditions x 1 seed(s) [0] x 30 dev30 prompts (30 rows per cell).
V = corrected Gurobi verdict on the final structure. S = frozen-OpenCLIP top-1 (exploratory).
J = V x S. Rates are per-prompt seed-means; CI = 95% percentile bootstrap over the 30 prompts.

## Physical validity V (Gurobi)

| ckpt | B=0 | B=50, R2 on | B=50, R2 off |
|---|---|---|---|
| ep1 | 0.100 [0.000,0.200] (3/30) | 0.367 [0.200,0.533] (11/30) | 0.033 [0.000,0.100] (1/30) |
| ep5 | 0.033 [0.000,0.100] (1/30) | 0.167 [0.033,0.300] (5/30) | 0.067 [0.000,0.167] (2/30) |

- verification gain ep1, B50_sup −B0: +0.267 [+0.067,+0.467]
- verification gain ep1, B50_nosup −B0: -0.067 [-0.200,+0.067]
- verification gain ep5, B50_sup −B0: +0.133 [+0.000,+0.300]
- verification gain ep5, B50_nosup −B0: +0.033 [-0.067,+0.167]
- training gain ep5 −ep1 at B0: -0.067 [-0.167,+0.000]
- training gain ep5 −ep1 at B50_sup: -0.200 [-0.433,+0.000]
- training gain ep5 −ep1 at B50_nosup: +0.033 [-0.067,+0.133]
- interaction under **B50_sup**: -0.133 [-0.367,+0.067] (n=30)
- interaction under **B50_nosup**: +0.100 [-0.067,+0.300] (n=30)
- **change in interaction** (new − old): +0.233 [+0.000,+0.500] (n=30); old -0.133, new +0.100

## Joint success J = V x S_clip

| ckpt | B=0 | B=50, R2 on | B=50, R2 off |
|---|---|---|---|
| ep1 | 0.000 [0.000,0.000] (0/30) | 0.000 [0.000,0.000] (0/30) | 0.000 [0.000,0.000] (0/30) |
| ep5 | 0.000 [0.000,0.000] (0/30) | 0.033 [0.000,0.100] (1/30) | 0.000 [0.000,0.000] (0/30) |

- verification gain ep1, B50_sup −B0: +0.000 [+0.000,+0.000]
- verification gain ep1, B50_nosup −B0: +0.000 [+0.000,+0.000]
- verification gain ep5, B50_sup −B0: +0.033 [+0.000,+0.100]
- verification gain ep5, B50_nosup −B0: +0.000 [+0.000,+0.000]
- training gain ep5 −ep1 at B0: +0.000 [+0.000,+0.000]
- training gain ep5 −ep1 at B50_sup: +0.033 [+0.000,+0.100]
- training gain ep5 −ep1 at B50_nosup: +0.000 [+0.000,+0.000]
- interaction under **B50_sup**: +0.033 [+0.000,+0.100] (n=30)
- interaction under **B50_nosup**: +0.000 [+0.000,+0.000] (n=30)
- **change in interaction** (new − old): -0.033 [-0.100,+0.000] (n=30); old +0.033, new +0.000

## Semantic recognition S (OpenCLIP top-1)

| ckpt | B=0 | B=50, R2 on | B=50, R2 off |
|---|---|---|---|
| ep1 | 0.067 [0.000,0.167] (2/30) | 0.133 [0.033,0.267] (4/30) | 0.167 [0.033,0.300] (5/30) |
| ep5 | 0.167 [0.033,0.300] (5/30) | 0.233 [0.100,0.400] (7/30) | 0.200 [0.067,0.367] (6/30) |

- verification gain ep1, B50_sup −B0: +0.067 [+0.000,+0.167]
- verification gain ep1, B50_nosup −B0: +0.100 [+0.000,+0.233]
- verification gain ep5, B50_sup −B0: +0.067 [-0.067,+0.200]
- verification gain ep5, B50_nosup −B0: +0.033 [-0.067,+0.133]
- training gain ep5 −ep1 at B0: +0.100 [+0.000,+0.233]
- training gain ep5 −ep1 at B50_sup: +0.100 [-0.033,+0.267]
- training gain ep5 −ep1 at B50_nosup: +0.033 [-0.067,+0.167]
- interaction under **B50_sup**: +0.000 [-0.133,+0.133] (n=30)
- interaction under **B50_nosup**: -0.067 [-0.200,+0.067] (n=30)
- **change in interaction** (new − old): -0.067 [-0.200,+0.067] (n=30); old +0.000, new -0.067

## Verdict resolution and sensitivity

| ckpt | condition | confirmed valid | confirmed invalid | unresolved | missing | V (unresolved=invalid) | V (unresolved=valid) |
|---|---|---|---|---|---|---|---|
| ep1 | B0 | 3 | 27 | 0 | 0 | 0.100 | 0.100 |
| ep1 | B50_sup | 11 | 19 | 0 | 0 | 0.367 | 0.367 |
| ep1 | B50_nosup | 1 | 29 | 0 | 0 | 0.033 | 0.033 |
| ep5 | B0 | 1 | 29 | 0 | 0 | 0.033 | 0.033 |
| ep5 | B50_sup | 5 | 25 | 0 | 0 | 0.167 | 0.167 |
| ep5 | B50_nosup | 2 | 28 | 0 | 0 | 0.067 | 0.067 |

Sensitivity: unresolved Gurobi verdicts counted as **valid** instead of invalid.
- ep1: B0 0.100 [0.000,0.200]  B50_sup 0.367 [0.200,0.533]  B50_nosup 0.033 [0.000,0.100]
- ep5: B0 0.033 [0.000,0.100]  B50_sup 0.167 [0.033,0.300]  B50_nosup 0.067 [0.000,0.167]
- ep5 minus ep1 at B0: -0.067 [-0.167,+0.000]
- ep5 minus ep1 at B50_sup: -0.200 [-0.433,+0.000]
- ep5 minus ep1 at B50_nosup: +0.033 [-0.067,+0.133]
- change in interaction (new minus old): +0.233 [+0.000,+0.500] (old -0.133 -> new +0.100)

## Rejection reasons (every candidate the validator saw)

| ckpt | condition | unsupported | collision | out_of_bounds | dims | format | truncated | eos | total candidates |
|---|---|---|---|---|---|---|---|---|---|
| ep1 | B50_sup | 694 | 195 | 0 | 0 | 0 | 0 | 0 | 3060 |
| ep1 | B50_nosup | 0 | 427 | 95 | 0 | 0 | 0 | 0 | 6546 |
| ep5 | B50_sup | 905 | 256 | 0 | 0 | 0 | 0 | 0 | 2607 |
| ep5 | B50_nosup | 0 | 608 | 0 | 0 | 0 | 0 | 0 | 4934 |

`unsupported` is R2. It must be 0 in B50_nosup and 0 in B0 (B0 never consults the rule).
The other five are R1 and must stay non-zero in every condition that runs the loop.

## Mechanism and cost (M1-style table)

| ckpt | condition | bricks | tokens | validator calls | rejections used | prompts with >=1 rejection | end=reject_exhausted | fallback budget_exhausted / step_cap / none | budget_exhausted % | step_cap % |
|---|---|---|---|---|---|---|---|---|---|
| ep1 | B0 | 216.3 | 2479 | 0.0 | 0.0 | 0.00 | 0 | 0 / 0 / 0 | 0.0 | 0.0 |
| ep1 | B50_sup | 245.4 | 3152 | 102.0 | 29.6 | 0.97 | 0 | 5 / 13 / 12 | 16.7 | 43.3 |
| ep1 | B50_nosup | 322.0 | 3900 | 218.2 | 17.4 | 0.93 | 0 | 3 / 5 / 22 | 10.0 | 16.7 |
| ep5 | B0 | 138.7 | 1558 | 0.0 | 0.0 | 0.00 | 0 | 0 / 0 / 0 | 0.0 | 0.0 |
| ep5 | B50_sup | 163.7 | 2274 | 86.9 | 38.7 | 1.00 | 0 | 10 / 15 / 5 | 33.3 | 50.0 |
| ep5 | B50_nosup | 164.2 | 2057 | 164.5 | 20.3 | 0.97 | 0 | 2 / 3 / 25 | 6.7 | 10.0 |

## End-reason counts

- ep1/B0: end counts {"eos": 29, "length": 1}
- ep1/B50_sup: end counts {"eos": 28, "length": 2}
- ep1/B50_nosup: end counts {"eos": 27, "max_bricks": 2, "length": 1}
- ep5/B0: end counts {"eos": 30}
- ep5/B50_sup: end counts {"eos": 30}
- ep5/B50_nosup: end counts {"eos": 28, "max_bricks": 2}

## Cost

- brickexp-abl-run1: 14 generation runs, 76.0 GPU-min (sum of per-run gpu_seconds), 91.7 wall-min inside those runs
- generated tokens: 462617; mean 2570 per output (37508 bricks total)
- Gurobi: 180 solves, 0.06 single-threaded CPU-hours, max 28.1s


