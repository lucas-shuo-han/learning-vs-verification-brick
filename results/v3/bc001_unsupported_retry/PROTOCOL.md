# BC-001 分析协议（在看结果之前固定）

本文件在生成任何统计结果之前写定。之后不得修改分类定义；若发现定义缺陷，
只能在报告里新增"协议修订记录"并同时给出新旧两版数字，不得覆盖。

## 0. 数据来源

原始逐砖日志：`results/v3/physics_rule_ablation/runs/eval_ruleab_*.jsonl`（18 个文件，540 行 = 540 个结构）。
生成引擎：`brickexp/brick_reject.py`（arm=`budget`，B=50，R=32 每步重试上限，
MAXB/MAXTOK/MAXCHK = 512/32768/4096）。回退臂由 `brickexp/brick_reject_ablate.py` 打完补丁后调用，
唯一差别是把 `local_check(..., support=True)` 降为 `support=False`。

每行记录里与本工单相关的字段：

- `log`：**逐候选**列表，每条 `{step, try, cand, res, eos, finish, T, seed}`。
  `step` = 该候选被生成时已接受的砖数；`try` = 该步内已用掉的重试数（接受后归零）。
- `res`：`local_check` 的返回，取值 `ok|format|dims|out_of_bounds|collision|unsupported|truncated`；
  空行 + EOS 时记为 `eos`（不消耗 check）。
- `checks`：真正调用过 `local_check` 的次数（= `log` 中 `res != "eos"` 的条数）。
- `rejections_used`：累计拒绝数（arm=budget 下每次拒绝消耗 1 单位预算）。
- `fallback_step` / `fallback_reason` / `n_free_lines`：预算或每步重试耗尽后，
  引擎对**整段结构**做一次自由生成，其行**不经过 `local_check`**，直接追加。

## 1. 候选的几何解释

`cand` 形如 `HxW (x,y,z)`，`LINE = (\d+)x(\d+) \((\d+),(\d+),(\d+)\)`。
体素集合 `cells = {(i,j,z) : x <= i < x+H, j <= j < y+W}`，即 `H` 是 **x 方向跨度**、
`W` 是 **y 方向跨度**，`z` 是层。合法尺寸 14 种（含 1x1、2x2）。

- `footprint` = `cells` 在 xy 平面的投影 `F`。
- `overlap(A,B)` = `|F_A ∩ F_B| > 0`。
- `gap(A,B)` = `F_A` 与 `F_B` 之间的切比雪夫间距（相邻 = 1；重叠 = 0）。
- `center(A)` = `F_A` 的质心。

以上全部直接照抄引擎的 `local_check`，不做任何新的几何约定。

## 2. 事件与分母

- **拒绝事件（per-rejection 分母）**：`log` 里 `res == "unsupported"` 的每一条。全量计入。
- **搜索 episode（per-episode 分母）**：同一 `step` 内、`try` 连续递增的一串**全部被拒**的候选，
  加上终结它的那个事件。终结方式只有两种：
  - 接受（`res == "ok"`，同 step 的 `try+1`）→ `resolved`
  - 该 step 再没有任何后续候选 → `unresolved`
  episode 不接受跨 step 合并。两个分母在报告里永远分开给，绝不混算。

## 3. 互斥行为分类（对"下一次尝试"打标）

对每个拒绝事件 A（step=s, try=k），取**同一 step 的下一个候选** B（try=k+1）。
按下列顺序判定，命中即停（顺序即优先级，保证互斥）：

| 代号 | 名称 | 判定条件 |
|---|---|---|
| `R6_none` | 无后续候选 | 同 step 不存在 try=k+1 的候选 |
| `R0_unparsed` | 无法解析 | B 不匹配 `LINE`（format / dims / truncated） |
| `R1_repeat` | 完全重复 | B 与 A 的 `(H,W,x,y,z)` 全等 |
| `R2_resize` | 同位置改尺寸 | `(x,y,z)` 相同，`(H,W)` 不同 |
| `R3_height` | 只改高度 | `(x,y)` 与 `(H,W)` 都相同，仅 `z` 不同 |
| `R4_local` | 局部区域移动 | `overlap(A,B)` 或 `gap(A,B) <= 2` |
| `R5_far` | 转移到新区域 | 以上都不成立（不重叠且 `gap > 2`） |

`gap <= 2` 的阈值理由：3 格以外已经是另一个建筑部位；1 格是紧邻，2 格是留一列空隙。
该阈值在看到任何转移距离分布之前确定，之后不再调整。

同时为每个事件记录**非互斥属性**（用于交叉分析，不替代上面的分类）：
`z_changed`、`dims_changed`、`xy_changed`、`overlap`、`gap`、`centroid_dist`、
B 在**当时 occ** 下的复核结果 `next_verdict`（见 §4）。

## 4. 拒绝理由是否被"修复"（负反馈利用度的直接度量）

`local_check` 的检查顺序是 format → dims → bounds → collision → support。
因此 `res == "unsupported"` 蕴含：格式合法、尺寸合法、在界内、**不碰撞**、仅缺下支撑。
对 B 用**同一 occ**（即 A 被拒时那一刻的已接受砖集合）重跑 `local_check`，得到 B 的分项状态：

- `next_supported_only`：B 不碰撞但**仍然**没有下支撑（即同一种错误重犯）
- `next_collision`：B 修好了支撑但撞了
- `next_accept`：B 完全通过
- `next_oob` / `next_format` / `next_dims`

并额外记录 B 是否"用最省的方式修好了支撑"：

- `repair_ground`：B 的 `z == 0`（z=0 天然合法支撑）
- `repair_under`：B 的 `z > 0`，但其 footprint 下方在该 occ 下**有**砖
- `no_repair`：B 的 `z > 0` 且下方无砖

这三者互斥，且与 §3 的分类正交（可以"局部移动"同时"修好了支撑"）。

## 5. 可行性上界（把"没找到"和"找不到"分开）

对给定 occ，把所有**合法放置**（14 种尺寸 × 全部界内位置）都用 `local_check` 过一遍，
得到 `p_ok(occ)` = 通过比例。这是**该状态下随机撒点也能命中的概率**，与模型无关。
用它作为"这个位置到底有多难找"的下界参照。

若 `p_ok` 很高而模型实际候选命中率很低 → 问题在**提议分布**，不在负反馈。
若 `p_ok` 本身很低 → 该步确实难，失败不该归因于模型。

`p_ok` 只依赖 occ，occ 只在接受时变化，因此按 (row, step) 去重后计算。为避免全量过慢，
若去重后状态数 > 1200，用固定种子 `sha256(row|step)` 抽 1200 个状态，并在报告里声明抽样。
抽样只是省时间，不改定义。

## 6. 训练信号的可用性分级（Task 4）

以 episode 为单位：

- **A 级（有直接监督证据）**：episode 在同一 step 内以"接受"终结。此时存在同一前缀下的
  `(拒绝候选, 接受候选)` 对，前缀 = caption + 该 step 之前所有被接受的砖（可从 `log` 完整重建），
  A 级样本数 = 该 episode 的拒绝次数。
- **B 级（只能作偏好信号）**：episode 内不止一个拒绝候选，但终结方式是接受——
  拒绝候选之间、拒绝与接受之间的相对次序可以作为 ranking，但没有绝对正解；
  若同一前缀下拒绝候选到接受候选的空间距离单调递减，则该 episode 额外具备"改进方向"信号。
- **C 级（不可用于训练）**：episode 以 `R6_none` 终结（step_cap / budget_exhausted / 上限）
  且该 step 没有被接受的砖。此上下文里没有任何正样本，
  其"续写"来自未经检查的自由生成，不是模型在该前缀下的选择。

分级只看日志结构，不看最终结构是否物理有效；最终有效性单独作为标签附加，不参与分级。

## 7. 事实/推测分界

- 日志里直接出现的量（候选、res、step、try、seed、n_free_lines）→ 事实。
- 由 `local_check` 重放得到的判定（复核 verdict、`p_ok`、支撑修复）→ 事实（确定性函数，可复现）。
- "模型在想什么"、训练会不会有效 → 推测，必须标注。
