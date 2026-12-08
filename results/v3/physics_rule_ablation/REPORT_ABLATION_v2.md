# 物理校验器规则消融实验报告

**研究问题**：旧 validator 的「下方支撑」规则（R2）与 SFT 训练数据不兼容，是否是此前「训练×验证」负交互的重要原因？

**任务定位**：稳定形状生成（Stable Shape Generation），不是施工指令生成。模型输出被当作最终结构的序列化，允许生成过程中暂时悬空、最终由上方连接固定。最终稳定性以修正协议的 Gurobi 判定（R5）为准，逐砖施工可行性不作为硬约束。

本报告由 `tools/ablation_report.py` 从本次实验的产物自动生成；文中每个数字都来自同目录下的`gurobi_ablation.json` / `clip_ablation.json` / `runs/`，没有手工转录。

## 1. 研究结论（≤300 字）

关闭下方支撑规则 R2 后，交互效应确实随之改变：-0.133 变为 +0.089，差值 +0.222 [+0.089, +0.356]（区间不含 0）。但校验器几乎失效：R2 开启时验证把物理有效性提升 +0.289（ep1）与 +0.156（ep5），关闭后变为 -0.011 与 +0.078。失败分解显示，关掉 R2 后 R1 挑不出毛病却整体不连通的结构占绝大多数，力学不稳极少——R2 补的正是 R1 看不见的那个缺口。因此 R2 更像有效的搜索启发式，而非应被移除的约束；联合成功率在 dev30 上过低，无法判断它对联合目标是否有益。

## 2. 实验清单（manifest）

| 项 | 值 |
|---|---|
| 基座 | `Qwen/Qwen2.5-1.5B-Instruct` + LoRA（E1 训练），CPU 合并为 fp16 |
| checkpoint | ep1 = `snap_237 (E1 第 1 epoch)`；ep5 = `snap_1185 (E1 第 5 epoch)` |
| 提示 | dev30 = `data/splits/p4_val30.jsonl`，30 条，21 个类别全覆盖 |
| seed | 设计为 0, 1, 2；实际完成 [0, 1, 2]（完整 2×3 设计的 seed：[0, 1, 2]） |
| 条件 | A `B0`；B `B50_sup`；C `B50_nosup` |
| 矩阵 | 2 checkpoint × 3 条件 × 30 提示 × 3 seed = **540 个输出** |
| 实际获得 | **540** 个输出 |
| 生成脚本 | `brickexp/brick_reject_ablate.py` → 未改动的 `brickexp/brick_reject.py` |
| 运行位置 | Kaggle 单个 kernel，T4，`-t 10800` |
| GPU 时间 | 生成部分 **2.48 GPU-小时**（各 run 的 `gpu_seconds` 之和，不含排队与装包） |
| 未决判决 | 0 个（Gurobi 超时 `checker_error`），占 0.0% |

### 2.1 矩阵完整性

预注册矩阵 540 个输出（3 个 seed × 30 个提示 × 2 checkpoint × 3 条件）**已全部完成**，分两批（batch s1、s2）在同一个 Kaggle 环境里补齐，每个 run 的原始输出与日志都保留在`kaggle_output/<batch>/` 下。三个 seed 都进入分析，按提示先对 seed 取均值再做配对 bootstrap。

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
| ep1 | **0.078** [0.033, 0.133]  (7/90) | **0.367** [0.244, 0.489]  (33/90) | **0.067** [0.022, 0.133]  (6/90) |
| ep5 | **0.033** [0.000, 0.089]  (3/90) | **0.189** [0.089, 0.300]  (17/90) | **0.111** [0.044, 0.189]  (10/90) |

![物理有效性 V（Gurobi，主指标）](fig_validity.png)

同图口径的四个关键对比（差值均按提示配对，括号为 95% CI）：

- **Q1 旧 R2 下 ep5 − ep1**：-0.178 [-0.322, -0.044]（30 个提示）
- **Q2 移除 R2 后 ep5 − ep1**：+0.044 [-0.044, +0.133]（30 个提示）
- **Q3a ep1 从旧规则换到新规则的收益**：-0.300 [-0.411, -0.189]
- **Q3b ep5 从旧规则换到新规则的收益**：-0.078 [-0.144, -0.011]
- **Q4 交互效应**：旧规则 -0.133 [-0.289, +0.022]；新规则 +0.089 [+0.000, +0.178]
- **Q4 交互效应之差（新 − 旧）**：+0.222 [+0.089, +0.356]（30 个提示）

### 联合成功率 J = V ∧ S（探索性）

| checkpoint | B=0（无生成时纠错） | B=50，旧 R1+R2 | B=50，仅 R1（关闭 R2） |
|---|---|---|---|
| ep1 | **0.000** [0.000, 0.000]  (0/90) | **0.011** [0.000, 0.033]  (1/90) | **0.000** [0.000, 0.000]  (0/90) |
| ep5 | **0.000** [0.000, 0.000]  (0/90) | **0.022** [0.000, 0.056]  (2/90) | **0.000** [0.000, 0.000]  (0/90) |

![联合成功率 J = V ∧ S（探索性）](fig_joint.png)

同一口径下联合成功率的关键对比：

- 旧 R2 下 ep5 − ep1：+0.011 [+0.000, +0.033]
- 移除 R2 后 ep5 − ep1：+0.000 [+0.000, +0.000]
- ep1 换规则的收益：-0.011 [-0.033, +0.000]
- ep5 换规则的收益：-0.022 [-0.056, +0.000]
- **交互效应之差（新 − 旧）**：-0.011 [-0.033, +0.000]

### 语义识别率 S（OpenCLIP，探索性代理）

| checkpoint | B=0（无生成时纠错） | B=50，旧 R1+R2 | B=50，仅 R1（关闭 R2） |
|---|---|---|---|
| ep1 | **0.067** [0.011, 0.144]  (6/90) | **0.133** [0.033, 0.256]  (12/90) | **0.144** [0.044, 0.267]  (13/90) |
| ep5 | **0.211** [0.100, 0.333]  (19/90) | **0.189** [0.089, 0.311]  (17/90) | **0.189** [0.078, 0.311]  (17/90) |

仅作探索性参考：未做阈值校准，分布变化后旧校准不可假定成立。

![语义识别率 S（OpenCLIP，探索性代理）](fig_semantic.png)

### 未决 Gurobi 判决与敏感性分析

全部 540 个结构中：确认有效 **76**，确认无效 **464**，未决（求解超时）**0**。主分析把未决计为无效（保守，与「触碰上限即失败」的冻结口径一致）。

| checkpoint | 条件 | 确认有效 | 确认无效 | 未决 | V（未决=无效，主分析） | V（未决=有效，敏感性） |
|---|---|---|---|---|---|---|
| ep1 | B0 | 7 | 83 | 0 | 0.078 | 0.078 |
| ep1 | B50_sup | 33 | 57 | 0 | 0.367 | 0.367 |
| ep1 | B50_nosup | 6 | 84 | 0 | 0.067 | 0.067 |
| ep5 | B0 | 3 | 87 | 0 | 0.033 | 0.033 |
| ep5 | B50_sup | 17 | 73 | 0 | 0.189 | 0.189 |
| ep5 | B50_nosup | 10 | 80 | 0 | 0.111 | 0.111 |

把未决改判为有效后，交互效应之差为 +0.222 [+0.089, +0.356]；主分析在正文中给出，两者结论方向一致或不一致在此并列，供读者判断。

## 4b. 为什么 R2 有用：失败原因分解（R1-only 组）

只看最终 Gurobi 判决无法区分「搭不稳」和「根本没连成一片」。这里对每个最终结构**独立**评估四类问题（互不排斥）：最终悬空（某块砖上下都没有砖）、整体不连通（存在体素连不到地面）、碰撞（占用了已占体素）、力学不稳（Gurobi 判定会坍塌）。完整分解与逐结构记录见 `failure_modes.md` / `failure_modes.json`，此处只给关键对照。

| checkpoint | 条件 | R1 抓不到的结构数 | 其中最终悬空 | 其中整体不连通 | 其中力学不稳 | 其中完全通过 |
|---|---|---|---|---|---|---|
| ep1 | B=0（无生成时纠错） | 16/90 | 6 | 9 | 3 | 7 |
| ep1 | B=50，旧 R1+R2 | 43/90 | 5 | 6 | 5 | 33 |
| ep1 | B=50，仅 R1（关闭 R2） | 67/90 | 55 | 61 | 6 | 6 |
| ep5 | B=0（无生成时纠错） | 6/90 | 3 | 3 | 0 | 3 |
| ep5 | B=50，旧 R1+R2 | 22/90 | 2 | 2 | 3 | 17 |
| ep5 | B=50，仅 R1（关闭 R2） | 66/90 | 55 | 56 | 1 | 10 |

关掉 R2 之后，R1 一条都挑不出毛病的结构有 133 个；这 133 个里 **117 个整体不连通**、7 个力学不稳、只有 16 个真正通过。留着 R2 时同样的子集是 65 个，其中不连通 8 个、通过 50 个。也就是说，R2 拦下的并不是「物理上能站住却被误杀」的结构，而是 R1 结构上看不见的那一类失败：砖块各自合法、但整体没有连到地面。这解释了为什么删掉 R2 后验证收益大幅缩水甚至归零——不是模型变得「更自由」，而是唯一在管结构连通的逐砖规则被拿掉了。注意：R1 之外的力学判定只在通过前几道闸门时才执行，因此「力学不稳」这一列是偏低的下界。

## 5. 机制、覆盖与成本

| checkpoint | 条件 | 砖块数 | token | 校验次数 | 实际拒绝 | 纠错覆盖比例 | 预算耗尽率 | 单步耗尽率 |
|---|---|---|---|---|---|---|---|---|
| ep1 | B0 | 211.8 | 2410 | 0.0 | 0.0 | 0.00 | 0.0% | 0.0% |
| ep1 | B50_sup | 238.3 | 3090 | 124.2 | 30.4 | 1.00 | 22.2% | 36.7% |
| ep1 | B50_nosup | 287.1 | 3520 | 234.7 | 20.5 | 1.00 | 15.6% | 12.2% |
| ep5 | B0 | 141.0 | 1586 | 0.0 | 0.0 | 0.00 | 0.0% | 0.0% |
| ep5 | B50_sup | 170.9 | 2328 | 90.3 | 35.7 | 1.00 | 31.1% | 48.9% |
| ep5 | B50_nosup | 165.5 | 2090 | 160.9 | 21.8 | 1.00 | 13.3% | 14.4% |

拒绝原因（每个候选一条记录，`unsupported` 就是 R2）：

| checkpoint | 条件 | unsupported | collision | out_of_bounds | dims | format | truncated |
|---|---|---|---|---|---|---|---|
| ep1 | B50_sup | 1977 | 696 | 62 | 0 | 0 | 0 |
| ep1 | B50_nosup | 0 | 1543 | 299 | 1 | 3 | 0 |
| ep5 | B50_sup | 2485 | 724 | 6 | 0 | 0 | 0 |
| ep5 | B50_nosup | 0 | 1958 | 1 | 0 | 0 | 0 |

`unsupported` 在 `B50_nosup` 与 `B0` 必须为 0；其余五项属于 R1，在每个真正跑了循环的条件下都应非零。这是 R2 开关是否真的生效、R1 是否真的仍然生效的直接证据。

- 生成共 1352063 token、109307 块砖。
- 生成阶段 GPU 时间 148.9 分钟（2.48 小时），这些 run 内部累计 wall 177.3 分钟。
- Gurobi：540 次判定，单线程累计 0.24 CPU-小时，单次最长 161 秒。
- 渲染：540 个四视角图；OpenCLIP 评分：540 个结构。

## 6. 对研究问题的明确回答

**q1 移除 R2 之后，ep5 相对 ep1 的物理劣势是否减弱？**是，点估计上减弱并反号：旧规则 -0.178 [-0.322, -0.044] → 新规则 +0.044 [-0.044, +0.133]。旧规则下这个劣势的区间不含 0，即 R2 在时 ep5 确实显著更差；移除 R2 后区间含 0，劣势不再可检出。

**q2 联合成功率是否改善？**没有可判别的改善。6 个胞的联合成功率为 0.000–0.022，ep1 与 ep5 换规则的收益 -0.011 与 -0.022，联合口径的交互效应之差 -0.011 [-0.033, +0.000]。dev30 上 V 与 S 同时命中的样本极少，该指标在本样本量下没有分辨力，不能用来支持或反对任何一侧。

**q3 R2 到底在起什么作用？**它是让校验器真正有效的那一环。关掉 R2 后，ep5 的收益从 +0.156 缩到 +0.078，只剩原来的约 50%，但区间仍未跨 0。绝对水平也从 0.367/0.189 跌到 0.067/0.111。机制上说得通：没有 R2，模型会一路加砖（ep1 平均 287 块，R2 开启时 238 块），而逐砖拒绝只拦得住碰撞与越界，拦不住最终失稳。

**q4 负交互该怎么解释？**旧规则 -0.133 [-0.289, +0.022]，新规则 +0.089 [+0.000, +0.178]，差值 +0.222 [+0.089, +0.356]。负交互与 R2 有明确关联，但更准确的说法是「R2 对两个 checkpoint 的收益不对称」，而不是「R2 有害」：R2 在场时两个 checkpoint 都因它受益，只是 ep1 受益更多。

## 7. 这组结果要求怎样修订原有结论

- 原先把「负交互」整体归因于验证器规则。这次消融只检验 R2 一条，R1（格式/尺寸/边界/碰撞）仍是硬约束，它的贡献没有被移除。
- 「负交互与 R2 有关」这一半**得到了支持**：关掉 R2 后交互效应从 -0.133 变为 +0.089，差值 +0.222 [+0.089, +0.356]，区间不含 0。统计上仍受限于 dev30 的 30 个提示，换成别的提示集不保证复现同一幅度。
- 「所以应该移除 R2」这一推论**被这组数据否证**。移除 R2 后物理有效性只剩 0.067–0.111，验证带来的收益被大幅压缩或抹平（逐条数值见第 4 节）。负交互消失的主因是两边一起变差，而不是大家都变好。
- 需要精读的一句话：R2 在场时 ep5 的物理有效性显著低于 ep1（见 q1），所以「负交互」本身是真实的；它的来源是收益分配不均，而不是 R2 让 ep5 变坏。换言之，交互效应是真实的，但把它解释成「R2 有害」就是错的。
- 真正需要解释的对象变成：为什么 ep5 从 R2 获益明显小于 ep1（ep1 +0.289 vs ep5 +0.156）。候选解释包括训练后期对逐砖可行性线索的利用方式变化、以及 R2 拒绝带来的步内重采样与 ep5 已学结构先验之间的摩擦；本次数据无法区分这些解释。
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

Outputs: 540 = 2 checkpoints x 3 conditions x 3 seed(s) [0, 1, 2] x 30 dev30 prompts (90 rows per cell).
V = corrected Gurobi verdict on the final structure. S = frozen-OpenCLIP top-1 (exploratory).
J = V x S. Rates are per-prompt seed-means; CI = 95% percentile bootstrap over the 30 prompts.

## Physical validity V (Gurobi)

| ckpt | B=0 | B=50, R2 on | B=50, R2 off |
|---|---|---|---|
| ep1 | 0.078 [0.033,0.133] (7/90) | 0.367 [0.244,0.489] (33/90) | 0.067 [0.022,0.133] (6/90) |
| ep5 | 0.033 [0.000,0.089] (3/90) | 0.189 [0.089,0.300] (17/90) | 0.111 [0.044,0.189] (10/90) |

- verification gain ep1, B50_sup −B0: +0.289 [+0.156,+0.433]
- verification gain ep1, B50_nosup −B0: -0.011 [-0.089,+0.067]
- verification gain ep5, B50_sup −B0: +0.156 [+0.067,+0.256]
- verification gain ep5, B50_nosup −B0: +0.078 [+0.011,+0.144]
- training gain ep5 −ep1 at B0: -0.044 [-0.111,+0.022]
- training gain ep5 −ep1 at B50_sup: -0.178 [-0.322,-0.044]
- training gain ep5 −ep1 at B50_nosup: +0.044 [-0.044,+0.133]
- interaction under **B50_sup**: -0.133 [-0.289,+0.022] (n=30)
- interaction under **B50_nosup**: +0.089 [+0.000,+0.178] (n=30)
- **change in interaction** (new − old): +0.222 [+0.089,+0.356] (n=30); old -0.133, new +0.089

## Joint success J = V x S_clip

| ckpt | B=0 | B=50, R2 on | B=50, R2 off |
|---|---|---|---|
| ep1 | 0.000 [0.000,0.000] (0/90) | 0.011 [0.000,0.033] (1/90) | 0.000 [0.000,0.000] (0/90) |
| ep5 | 0.000 [0.000,0.000] (0/90) | 0.022 [0.000,0.056] (2/90) | 0.000 [0.000,0.000] (0/90) |

- verification gain ep1, B50_sup −B0: +0.011 [+0.000,+0.033]
- verification gain ep1, B50_nosup −B0: +0.000 [+0.000,+0.000]
- verification gain ep5, B50_sup −B0: +0.022 [+0.000,+0.056]
- verification gain ep5, B50_nosup −B0: +0.000 [+0.000,+0.000]
- training gain ep5 −ep1 at B0: +0.000 [+0.000,+0.000]
- training gain ep5 −ep1 at B50_sup: +0.011 [+0.000,+0.033]
- training gain ep5 −ep1 at B50_nosup: +0.000 [+0.000,+0.000]
- interaction under **B50_sup**: +0.011 [+0.000,+0.033] (n=30)
- interaction under **B50_nosup**: +0.000 [+0.000,+0.000] (n=30)
- **change in interaction** (new − old): -0.011 [-0.033,+0.000] (n=30); old +0.011, new +0.000

## Semantic recognition S (OpenCLIP top-1)

| ckpt | B=0 | B=50, R2 on | B=50, R2 off |
|---|---|---|---|
| ep1 | 0.067 [0.011,0.144] (6/90) | 0.133 [0.033,0.256] (12/90) | 0.144 [0.044,0.267] (13/90) |
| ep5 | 0.211 [0.100,0.333] (19/90) | 0.189 [0.089,0.311] (17/90) | 0.189 [0.078,0.311] (17/90) |

- verification gain ep1, B50_sup −B0: +0.067 [+0.011,+0.133]
- verification gain ep1, B50_nosup −B0: +0.078 [+0.022,+0.156]
- verification gain ep5, B50_sup −B0: -0.022 [-0.089,+0.056]
- verification gain ep5, B50_nosup −B0: -0.022 [-0.089,+0.056]
- training gain ep5 −ep1 at B0: +0.144 [+0.056,+0.244]
- training gain ep5 −ep1 at B50_sup: +0.056 [-0.000,+0.122]
- training gain ep5 −ep1 at B50_nosup: +0.044 [-0.022,+0.111]
- interaction under **B50_sup**: -0.089 [-0.178,+0.000] (n=30)
- interaction under **B50_nosup**: -0.100 [-0.189,-0.011] (n=30)
- **change in interaction** (new − old): -0.011 [-0.044,+0.022] (n=30); old -0.089, new -0.100

## Verdict resolution and sensitivity

| ckpt | condition | confirmed valid | confirmed invalid | unresolved | missing | V (unresolved=invalid) | V (unresolved=valid) |
|---|---|---|---|---|---|---|---|
| ep1 | B0 | 7 | 83 | 0 | 0 | 0.078 | 0.078 |
| ep1 | B50_sup | 33 | 57 | 0 | 0 | 0.367 | 0.367 |
| ep1 | B50_nosup | 6 | 84 | 0 | 0 | 0.067 | 0.067 |
| ep5 | B0 | 3 | 87 | 0 | 0 | 0.033 | 0.033 |
| ep5 | B50_sup | 17 | 73 | 0 | 0 | 0.189 | 0.189 |
| ep5 | B50_nosup | 10 | 80 | 0 | 0 | 0.111 | 0.111 |

Sensitivity: unresolved Gurobi verdicts counted as **valid** instead of invalid.
- ep1: B0 0.078 [0.033,0.133]  B50_sup 0.367 [0.244,0.489]  B50_nosup 0.067 [0.022,0.133]
- ep5: B0 0.033 [0.000,0.089]  B50_sup 0.189 [0.089,0.300]  B50_nosup 0.111 [0.044,0.189]
- ep5 minus ep1 at B0: -0.044 [-0.111,+0.022]
- ep5 minus ep1 at B50_sup: -0.178 [-0.322,-0.044]
- ep5 minus ep1 at B50_nosup: +0.044 [-0.044,+0.133]
- change in interaction (new minus old): +0.222 [+0.089,+0.356] (old -0.133 -> new +0.089)

## Rejection reasons (every candidate the validator saw)

| ckpt | condition | unsupported | collision | out_of_bounds | dims | format | truncated | eos | total candidates |
|---|---|---|---|---|---|---|---|---|---|
| ep1 | B50_sup | 1977 | 696 | 62 | 0 | 0 | 0 | 0 | 11177 |
| ep1 | B50_nosup | 0 | 1543 | 299 | 1 | 3 | 0 | 0 | 21125 |
| ep5 | B50_sup | 2485 | 724 | 6 | 0 | 0 | 0 | 0 | 8126 |
| ep5 | B50_nosup | 0 | 1958 | 1 | 0 | 0 | 0 | 0 | 14477 |

`unsupported` is R2. It must be 0 in B50_nosup and 0 in B0 (B0 never consults the rule).
The other five are R1 and must stay non-zero in every condition that runs the loop.

## Mechanism and cost (M1-style table)

| ckpt | condition | bricks | tokens | validator calls | rejections used | prompts with >=1 rejection | end=reject_exhausted | fallback budget_exhausted / step_cap / none | budget_exhausted % | step_cap % |
|---|---|---|---|---|---|---|---|---|---|
| ep1 | B0 | 211.8 | 2410 | 0.0 | 0.0 | 0.00 | 0 | 0 / 0 / 0 | 0.0 | 0.0 |
| ep1 | B50_sup | 238.3 | 3090 | 124.2 | 30.4 | 1.00 | 0 | 20 / 33 / 37 | 22.2 | 36.7 |
| ep1 | B50_nosup | 287.1 | 3520 | 234.7 | 20.5 | 1.00 | 0 | 14 / 11 / 65 | 15.6 | 12.2 |
| ep5 | B0 | 141.0 | 1586 | 0.0 | 0.0 | 0.00 | 0 | 0 / 0 / 0 | 0.0 | 0.0 |
| ep5 | B50_sup | 170.9 | 2328 | 90.3 | 35.7 | 1.00 | 0 | 28 / 44 / 18 | 31.1 | 48.9 |
| ep5 | B50_nosup | 165.5 | 2090 | 160.9 | 21.8 | 1.00 | 0 | 12 / 13 / 65 | 13.3 | 14.4 |

## End-reason counts

- ep1/B0: end counts {"eos": 87, "length": 3}
- ep1/B50_sup: end counts {"eos": 85, "length": 4, "max_bricks": 1}
- ep1/B50_nosup: end counts {"eos": 81, "max_bricks": 7, "length": 2}
- ep5/B0: end counts {"eos": 90}
- ep5/B50_sup: end counts {"eos": 90}
- ep5/B50_nosup: end counts {"eos": 87, "max_bricks": 3}

## Cost

- brickexp-abl-run1: 14 generation runs, 76.0 GPU-min (sum of per-run gpu_seconds), 91.7 wall-min inside those runs
- brickexp-abl-s1b: 4 generation runs, 28.6 GPU-min (sum of per-run gpu_seconds), 34.0 wall-min inside those runs
- brickexp-abl-s2: 6 generation runs, 44.2 GPU-min (sum of per-run gpu_seconds), 51.6 wall-min inside those runs
- generated tokens: 1352063; mean 2504 per output (109307 bricks total)
- Gurobi: 540 solves, 0.24 single-threaded CPU-hours, max 160.5s


