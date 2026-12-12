"""Append the EVAL-0 section to RESEARCH_LOG.md (append-only, LF, UTF-8 no BOM)."""
import os

ROOT = (__import__("os").environ.get("BRICK_ROOT", __import__("os").getcwd()) + "")
LOG = os.path.join(ROOT, 'RESEARCH_LOG.md')

SECTION = """
## EVAL-0 物理评测器对账（2026-11-30）

**触发**：SR-001 指出"本地 Gurobi 与官方不一致（7/20 参考结构）、发布 `stability_scores` 可疑、任何历史物理有效率都不可跨口径比较"。EVAL-0 的任务是把这件事定性并（若可能）冻结口径。CPU only、零 GPU、零训练、零生成、零付费、未动历史产物、未续跑 BC-004/A1/B1/MECH-1。

### 结论

1. **`stability_analysis.py:472-474` 的 `return np.ones(...)` = "求解器没给出 OPTIMAL 解"**（按 `Model.Status` 判定，非变量名）。它把 `INFEASIBLE`（可证不可行）、`ITERATION_LIMIT`/`NUMERIC`（算不下去）、`UNBOUNDED`（模型缺陷）混成一类，**绝不表示稳定**。运行时后果更重：全 ones → `max()==1` → `first_unstable_brick` 命中第 0 块 → **整个结构被清空、从零重生成，并消耗一次回滚预算**。实测本模型几乎不会不可行（残差是软约束、接触力无界），故该分支现实中只可能由 limit/numeric 触发。
2. **"两套本地实现互相打架"被证伪**：`vendor` 与 `brickexp/stability_patched.py` 在同一 solver 下、16/16 fixtures 完全一致；差异只有残差容差、非最优处理、可选纯 LP。**物理定义没有分歧。**
3. **真实分歧是一维的、来自数值**：58 个参考结构上，official 与 patched 一致率 65.5%，**20 例分歧全部是 `official=UNSTABLE / patched=STABLE`，反向 0 例，116/116 求解状态 OPTIMAL**。放宽残差容差只可能消除假不稳，不可能制造不稳 —— 故归因为 **vendor 的 `>0` 精确残差判据撞上 gurobipy 14 的 1e-9 级残差**。这同时**追溯解释了 SR-001 的"7/20 参考结构不稳"**：那是伪影，不是物理差异。
4. **模型是"允许胶水"的**：F05（2x4 架在 1x1 上）、F10（1x8 单端搭柱顶）、F07（8x8 双层桌面+四腿）、F16（桌面第一块只搭一条腿）全部 **STABLE**；而 F09（三砖跨两柱、中间砖正下方全空）**UNSTABLE**。判据不是"质心在不在支撑多边形内"，而是**"每块砖是否有下方 stud 接触、且 5 个平衡残差可解为零"**。所以"悬空"不自动等于不稳定，"连通"也不等于稳定（F04/F09 连通但物理不稳）。
5. **摩擦容量不 binding**：T_=0.98 N，实测最高利用率 0.108（F05，0.106 N）。20 层 1x1 柱底部利用率 0。**决定判定的是残差，不是摩擦打满**——我们此前把注意力放在"支撑"上是抓错了变量。
6. **服务不暴露物理判定**：Demo 返回体只有 `uid/prompt/T/seed/max_bricks/max_rejections/max_regenerations/时间戳/generation_time/rendering_time/output_txt`，`rejection_reasons` 与 `n_regenerations` 只打服务端日志。**SR-001 §2.5 那条"改 max_regenerations 输出不变 ⇒ 服务端判稳"的推断本轮明确撤回。**
7. **发布 `stability_scores` 字段不可用**：300 个抽样行最大值恒为 1.0，且**全数组没有一个 0**（min 0.88–0.999，7900/8000 体素恰为 1.0）。发布代码的 heatmap 必然在空体素写 0，任何稳定的 20³ 结构都应有大量 0 → **该字段无法用发布代码复算，不能当"每块砖的稳定分"**。语义归为 Unknown，禁止再用。

### 交付

`results/v3/eval0_physics_reconciliation/`：`EVAL0_REPORT.md`、`FROZEN_PROTOCOL.md`（**STATUS: PROVISIONAL**）、`fixture_manifest.json`、`fixture_results.tsv`、`reference_200_results.tsv`、`evaluator_agreement.json`、`solver_status_audit.json`、`discrepancy_atlas/disagreements.tsv`、`reference_200_raw.jsonl`、`tolerance_sweep.json`、以及 `eval0_lib.py`/`t0`~`t3` 可复跑脚本。

### 冻结状态

6 条冻结标准中 **5 条通过**；第 4 条（200 个结构跑满）**未完成**：两个实现都是 MIP，300+ 块结构要 5–8 分钟，本轮以 6 进程并行 + 可续跑 JSONL 执行，撰写时完成 **58/200**。因此 `FROZEN_PROTOCOL.md` 标为 **PROVISIONAL**，生效条件写死：跑满 200 且一致率仍为一维。

主指标定为 **P-frozen = 同一 MIP 模型 + 残差判据 1e-6 + 非最优一律 INDETERMINATE + 输入先查碰撞**；同时并列上报 **P-official**（原码语义）与 **connectivity**（历史列，不得单独作为"有效"）。改的只是判定阈值，模型变量/约束/目标一行未动，且两列都报。

### 下一步建议

**先做 EVAL-1（约 1 CPU 小时、零生成）**：用 P-frozen 重标定已存盘的历史结果（BC-003 的 175 个结构、`eval_ruleab_*`、SR-001 的 10 个 demo 输出），产出"旧数字→新口径"对照表。止损：若历史有效率变动 >15pp，历史结论标"口径已过期"；若 <5pp，连通性可保留为廉价代理。**MECH-1（生成实验）等 EVAL-1 之后再谈**，且必须双列报告。
"""

with open(LOG, 'r', encoding='utf-8', newline='') as f:
    old = f.read()
before = len(old.encode('utf-8'))
if 'EVAL-0 物理评测器对账' in old:
    raise SystemExit('section already present')
if not old.endswith('\n'):
    old += '\n'
new = old + SECTION
with open(LOG, 'w', encoding='utf-8', newline='') as f:
    f.write(new)
print('before', before, 'after', len(new.encode('utf-8')))
print('FFFD', new.count('\ufffd'), 'CR', new.count('\r'))
