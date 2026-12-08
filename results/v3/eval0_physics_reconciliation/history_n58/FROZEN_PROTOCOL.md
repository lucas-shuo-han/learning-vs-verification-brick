# FROZEN_PROTOCOL — 物理评测口径（主指标）

**STATUS: FROZEN（冻结于 2026-11-30）**

生效依据（EVAL-0 的 6 条标准全部通过）：
1. `t2b_reference200_par.py` 跑满 **200/200**（`reference_200_raw.jsonl`，structure_id 无重复）；
2. 一致率 72.5%（145/200），分歧 **55 例全部一维**（`official=UNSTABLE / patched=STABLE`，反向 0 例），两实现 **400/400 求解状态 OPTIMAL**；
3. 16 个受控 fixture 全部有独立论证的预期；
4. 坐标归一化 200/200 逐字节往返成功；
5. 发布 `stability_scores` 与官方服务两端已归类为"不可自证"，不再使用。

**复核条件**（任一出现即回到 PROVISIONAL）：更换 gurobipy 主版本、更换 solver 参数、或在新数据上出现**反向**分歧（official=STABLE / patched=UNSTABLE）。

---

## 1. 主指标定义（P-frozen）

对一条砖块文本 `text`：

```
1. 解析：每行必须匹配 ^(\d+)x(\d+) \((\d+),(\d+),(\d+)\)$
   - 任一行的 (h,w) 不在 14 种允许尺寸内     -> INDETERMINATE(格式)
   - 解析出的砖数 != 正则匹配数             -> INDETERMINATE(格式)
2. 几何合法化（评测器前置条件，必须做，否则会出现 F14 的假阳性）
   - 越界（x+h>20, y+w>20, z>=20）           -> INDETERMINATE(输入)
   - 碰撞（同一体素被两块砖占据）            -> INDETERMINATE(输入)
3. 构造 BrickStructure -> to_json()，两个实现拿到同一个对象
4. 求解稳定性 MIP（与官方同一模型：接触点、摩擦容量 T_=0.98 N、α=0.001、β=1e-6）
   - Status == OPTIMAL                       -> 继续
   - Status == INFEASIBLE / INF_OR_UNBD      -> UNSTABLE(可证不可行)
   - Status ∈ {ITERATION_LIMIT, TIME_LIMIT,
               NUMERIC, UNBOUNDED, 其它}     -> INDETERMINATE(求解器)
5. verdict = STABLE  if scores.max() < 1
             UNSTABLE otherwise            (残差判据用 > 1e-6，见 §2)
```

**返回值必须携带**：`verdict`、`status`、`max_score`、`n_unstable_voxels`、`solver_seconds`、`impl`、`tol`。
**任何情况下，非最优求解都不得记为 STABLE。**

## 2. 容差与参数（写死）

| 参数 | 值 | 理由 |
|---|---|---|
| `tol`（残差判据） | **1e-6** | 比最轻砖的重量 0.0042 N 小 4000×，比接触容量 0.98 N 小 1e6×；而实测残渣在 1e-9 量级 |
| `world_dimension` | (20,20,20) | 任务定义 |
| `alpha`, `beta`, `T`, `g`, 砖单元尺寸 | 0.001 / 1e-6 / 100 / 9.8 / 0.0096 / 0.0078 | 官方默认，不改 |
| `lp` | **False**（MIP，官方形式） | 纯 LP 形式只在诊断时用，不作主口径 |
| `grb_params` | 默认 `{}` | `NumericFocus=3` 只作加速开关，启用时必须在结果里记录 |
| `time_limit` | **None**（不设） | 设了会把超时变成 INDETERMINATE，需显式记录；主口径不设 |

## 3. 三个指标并列上报（不许只报一个）

| 列名 | 含义 | 用途 |
|---|---|---|
| `P-frozen` | 本文件 §1 的判定 | **主指标**，跨实验可比 |
| `P-official` | vendor 原码：残差 `>0`、非最优→全 1.0 | 仅用于与本轮及上游代码对照 |
| `connectivity` | 图连通 + 无 floating | 仅作历史对照附录列，**不得单独作为"有效"** |

## 4. 必须同时报告的元信息

- 样本数 N、抽样规则、被排除的输入（格式/越界/碰撞）计数；
- 三种 verdict 的分布，**INDETERMINATE 不得合并进任何一边**；
- 求解状态分布；
- 若使用 P-official，必须同时给出与 P-frozen 的一致率与分歧方向。

## 5. 已知不可用/不可比的东西

1. 数据集字段 `stability_scores`：**不可用**（与发布代码矛盾，空体素应为 0 而全数组为 1.0）。
2. 官方在线 Demo：**不返回物理判定**，只能拿到渲染图与砖块文本；不得用"输出是否变化"推断稳定性。
3. 历史数字（BC-001/002/003、消融表、SR-001 的 4/10、13/20）：建立在连通性或 P-official 上，**在 EVAL-1 重标定前不得与 P-frozen 结果并列比较**。

## 6. 实现指针

- 官方实现（只读，不修改）：`vendor/BrickGPT/src/brickgpt/stability_analysis/stability_analysis.py`
- 项目副本：`brickexp/stability_patched.py`（三处差异：tol 判据、非最优抛错、可选纯 LP）
- 本轮对账工具：`results/v3/eval0_physics_reconciliation/eval0_lib.py`
- 夹具：`t1_fixtures.py` → `fixture_manifest.json` / `fixture_results.tsv`
- 200 结构：`t2b_reference200_par.py` → `reference_200_raw.jsonl` → `t3_aggregate.py`
