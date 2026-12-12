# BC-002 分析协议（在看结果之前固定）

工单：Unchecked Fallback 的因果机制审计。禁止新生成 / 训练 / GPU / 付费算力。
数据：`results/v3/physics_rule_ablation/runs/eval_ruleab_*.jsonl`（18 文件 / 540 行），
以及同目录已冻结的 `gurobi_ablation.json`。

## 0. 术语

- **检查段（checked loop）**：`brick_reject.py` L76–L110 的逐砖循环，每次候选都过 `local_check`。
- **自由补全段（fallback）**：L111–L121。预算或每步重试耗尽后，对整段结构做**一次**自由生成，
  其输出行**不经过 `local_check`**，直接追加进结构。
- **fallback 结构**：`n_free_lines > 0` 的行。三类：
  `step_cap`（每步 `tries>=32`）、`budget_exhausted`（`rej>=50`）、`budget_zero`（B=0 臂，一行未检查）。
- **prefix**：检查段接受的砖，按接受顺序（`log` 中 `res=="ok"` 的 `cand`）。
- **suffix**：`attempts[0].raw` 去掉前 `len(prefix)` 行后剩下的行。
- **Full**：`prefix + suffix`，必须与冻结的 `raw` 逐字相等（否则本工单作废）。
- **Prefix-only**：只有 `prefix`。

## 1. 边界重建（Task 1）必须通过的断言

对每个 fallback 结构：

1. `raw[:len(prefix)] == prefix`（逐元素相等）；
2. `len(suffix) == n_free_lines`；
3. `"\n".join(prefix + suffix) == raw`；
4. `len(prefix)` == `log` 中 `res=="ok"` 的条数；
5. `fallback_step` == 检查段结束时已接受砖数。

任一条失败即记录并**从主分析中剔除**（同时报告剔除数量）。不做任何"修补式"重建。

**范围声明**：`budget_zero`（B0 臂）的 prefix 为空。空 prefix 在 `check()` 里必然判 `format`，
所以这一类在 4 向对照表里是平凡无效。主表只含 prefix 非空的 `step_cap` + `budget_exhausted`
（175 行），B0 的 180 行单列一节报告。

## 2. 逐砖检查（Task 2）

对 suffix 的每一块砖，在"prefix + 它之前的 suffix 砖"构成的 `occ` 上判定，字段互不覆盖：

| 字段 | 定义 |
|---|---|
| `fmt_ok` | 匹配 `HxW (x,y,z)` |
| `dims_ok` | `(H,W)` ∈ 14 种允许尺寸 |
| `in_bounds` | `0<=x, x+H<=20, 0<=y, y+W<=20, 0<=z<20` |
| `collides` | 与已有砖的体素相交 |
| `unsupported` | `z>0` 且 footprint 下方在该 `occ` 下无砖（R2） |
| `floats_final` | 最终结构（prefix+全部 suffix）中该砖上下都没有任何砖（R3，与插入顺序无关） |
| `grounded` | 加入后是否经"footprint 相交 + |Δz|=1"链连到 z==0 的砖（R4） |
| `root_grounded` | 该砖所在连通分量是否含接地砖 |

`illegal` = `not fmt_ok or not dims_ok or not in_bounds or collides or unsupported`。
**第一块非法砖（FIB）** = suffix 中最小的 `illegal` 索引。

### 两个变体（工单要求分开报告）

- **主分析（faithful）**：结构与生成器实际行为一致 —— 全部 suffix 行都在结构里，无论是否非法。
- **敏感性（stop-at-first-illegal）**：`prefix + suffix[:FIB]`（无非法砖则等于 Full）。
  这是"如果遇到第一块非法砖就停手"的反事实，**不是**生成器的真实行为。

## 3. 物理对照（Task 3）

对每个 fallback 结构，用**冻结的 Gurobi 协议**分别检查 A=Prefix-only 与 B=Full：

```python
check(text, use_gurobi=True, gurobi_kwargs={"threads": 1, "time_limit": 600, "grb_params": {}})
```

（与 `gurobi_ablation.py` 完全一致；这是 R5 的唯一口径。）

B 的判决直接取冻结的 `gurobi_ablation.json`（同一协议产出），并**随机抽 40 个重解**验证本地可复现；
A 的判决全部新解。求解器报错/超时记为 `checker_error`，不得回退到 connectivity。

### 分层报告（禁止合并）

`check()` 的返回顺序是 format → bounds → collision → floating → stability，所以一个结构只报**第一个**
失败。因此必须另外独立计算并分别报告：

| 层 | 判据 | 来源 |
|---|---|---|
| R1 | format / dims / bounds / collision | 我自己的逐砖检查（与 `local_check` 同义） |
| R2 | 任一块 `z>0` 且下方无砖 | 自己对最终结构逐砖计算 |
| R3 | `brick_floats`（上下都空） | `check()` 的 `floating` |
| R4 | 不接地连通 / 多连通分量 | 我自己按"footprint 相交+相邻 z"建图 |
| R5 | Gurobi 力学稳定性 | `check()` 的 `unstable` / `ok` |

**R5=ok 不等于整体合格**：报告里每个"有效"都必须注明是哪一层的有效。

### 四向转移

A、B 各取 `check()` 的 `ok`（即 R1+R3+R5 全过）作为"冻结口径有效"，另有 R1+R2+R3+R4 的"结构口径"。

| | B 有效 | B 无效 |
|---|---|---|
| **A 有效** | VV | **VI（fallback 破坏）** |
| **A 无效** | **IV（fallback 补足）** | II |

## 4. 机制定位（Task 4）

1. FIB 的类型分布（format/dims/越界/碰撞/R2）；
2. fallback 是否集中破坏已有稳定支撑：统计 suffix 砖里 `unsupported` 的比例、suffix 是否引入新的不接地分量、prefix 原有接地分量是否被打断；
3. 重复位置 / 碰撞 / 越界的比例：suffix 内部候选字符串重复率、同一 `(H,W,x,y,z)` 重复率；
4. ep1 vs ep5：逐结构配对（同 prompt、同 seed），比较 prefix 长度、suffix 长度、viability；
5. B=50 下的失败归因：把 II 类拆成"prefix 已失败"与"fallback 引入失败"两部分，给出
   `fallback 归因失败占比 = VI / (VI + II)`——**这是描述性分解，不是因果效应**；
6. 类别差异：按 label 给出 VI 率与 suffix 非法率，分母为该类 fallback 结构数。

## 5. 事实 / 解释 / 假设三级

- **已证实**：可由代码路径或确定性重算得到的（边界断言、逐砖判决、R1–R5 各层）。
- **有数据支持的解释**：统计量与其分母明确、无混淆方向性错误（如 VI 率、FIB 类型分布）。
- **未证实的因果假设**：任何"如果去掉 fallback 就会更好"的整体判断。因为
  prefix 是在"预算已耗尽"的条件下产生的，去掉 suffix 得到的是一个**未完成的结构**，
  不是"模型本来会生成的结构"。这一点必须在报告里显式写出。
