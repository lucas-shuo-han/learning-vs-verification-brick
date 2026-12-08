# RUN_LOG — R2 rule ablation (physics validator rule ablation)

Independent log for this experiment only, per the 2026-11-30 research instruction. `RESEARCH_LOG.md`
is owned by another session and is **not** touched here; merging is the user's decision.

Companion documents: `results/v3/physics_rule_audit/REPORT.md` (the audit that motivated this),
`docs/KAGGLE_RUNBOOK.md` (proven Kaggle recipe), `preflight.json` (local checks).

## 0. What is being run, frozen

| | |
|---|---|
| Question | Is the old validator's below-support rule (R2) incompatible with the SFT data, and is that a main cause of the earlier negative training×verification interaction? |
| Model | E1 `ep1` = `results/long_A/final/snap_237`, `ep5` = `snap_1185` |
| Base | `Qwen/Qwen2.5-1.5B-Instruct`, LoRA merged to fp16 |
| Prompts | dev30 = `data/splits/p4_val30.jsonl` (30 rows, no `idx` field → index by position) |
| Seeds | 0, 1, 2 |
| A `B0` | `--arm budget --budget 0` — one whole-structure readout, no step rule can fire |
| B `B50_sup` | `--arm budget --budget 50` — R1 + R2, the frozen historical condition |
| C `B50_nosup` | same + `--no_support` — R1 only, R2 disabled |
| Matrix | 2 ckpt × 3 conditions × 30 prompts × 3 seeds = **540 outputs** |
| Unchanged | temperature 0.6, top_p 1.0, top_k −1, per-request seed = `sha256(seed,idx,step,try)`, global rejection budget 50, per-step cap 32, chunk 24 tokens, free-generation fallback, ≤512 bricks, 32768 tokens, 4096 checks |

The only difference between B and C is the below-support rejection. `brickexp/brick_reject.py` is
**not** modified: `brickexp/brick_reject_ablate.py` monkeypatches the module-level `local_check` so
the `support=True` branch is never taken, then delegates to the untouched `main()`.

This is *not* the cancelled 540-output ablation that removed the 32-try step cap.

## 1. Local preflight — 45/45 PASS

Runner: `python tools/ablation_preflight.py` → `preflight.json`.

Bugs this caught before spending GPU time:

1. **`merge()` looked for `snaps/ep1` while the dataset stores `snaps/snap_237`.** Predicted by
   `docs/KAGGLE_RUNBOOK.md` §0.3. Fixed with an explicit `CKPT_SNAP = {ep1: snap_237, ep5: snap_1185}`.
2. **Kernel config was injected as a raw JSON object**, so `json.loads(__CONFIG__)` got a dict.
   Now injected as `json.loads(r"""...""")`.
3. Bounds test used `1x1 (19,19,0)`, which is *inside* a 20³ grid — the test, not the code, was
   wrong. Corrected to `1x1 (20,5,0)`.
4. Dataset readiness was decided from `datasets list -m` text, whose column order let the trailing
   vote-count `0` be read as the byte size. Replaced with a per-file comparison against
   `datasets files --csv`.

Verified locally:

- kernel source compiles (`ast.parse`) and no `__PLACEHOLDER__` survives;
- dataset mount resolution exercised on the **real shipped kernel functions** for both layouts Kaggle
  has actually produced (`/kaggle/input/<slug>` and `/kaggle/input/datasets/<owner>/<slug>`);
- hard stop on: missing adapter, missing vendor module, 31 prompts instead of 30, no dataset mounted;
- R2 switch on the real package: R2-on rejects a hovering brick, R2-off accepts it, and
  dims / collision / out_of_bounds / format still fire in both;
- the wrapper strips only its own flags and leaves every other argv element byte-identical;
- `python -m brickexp.brick_reject_ablate --help` works, all forwarded flags exist;
- smoke plan = 6 runs × 5 prompts = 30; full plan = 18 runs × 30 = 540; every full tag matches
  `analyze_ablation.py`'s `^eval_ruleab_(ep\d+)_(B\d+(?:_sup|_nosup)?)_s(\d+)$`, and smoke tags do not.

### Dataset reuse (no upload)

`python tools/kaggle_rule_ablation.py --stage dataset` compares the local staging to
`lucasshuohan/brickexp-rule-ablation` **file by file**: 60/60 files identical in size, including
`snaps/snap_1185/adapter_model.safetensors` and `brickexp/brick_reject_ablate.py`. The dataset
listing's total is the zip size (137,005,942 B) and is *not* comparable to the 148,174,933 B of
stored files — that mismatch was a red herring, not a stale upload. No re-upload needed.

## 2. Smoke runs already on record (2026-11-29, kept unchanged)

| kernel | outcome |
|---|---|
| `brickexp-gpu-ping-p100` | COMPLETE — T4, torch 2.11.0+cu130, Python 3.13 |
| `brickexp-ping-ds` | COMPLETE — mount layout probe |
| `brickexp-abl-smoke` | COMPLETE, but 6/6 conditions `EXC`: dataset not at the assumed path, so `vllm` was installed for nothing |
| `brickexp-abl-smoke2` | ERROR — `input listing: ['datasets']` |
| `brickexp-abl-smoke3` | QUEUED, deleted (cancelled) |

Logs kept in `kaggle_output/smoke/`. Zero generation output was produced by any of them.

## 3. Launch — one kernel, three stages

`python tools/kaggle_rule_ablation.py --stage push --slug brickexp-abl-run1`
→ `kernels push -p dist/kaggle_ablation/kernel_brickexp-abl-run1 --accelerator NvidiaTeslaT4 -t 10800`

Runbook §7.1: one session for everything. The kernel does, in order:

- **Stage A** — locate the dataset by content, verify 14 required files + 30 prompts, copy to
  `/kaggle/temp`, assert the R2 switch, `pip install vllm peft gurobipy networkx numpy` +
  `pip uninstall torchao` (runbook §3), merge both LoRAs on CPU, one 24-token vLLM probe.
- **Stage B** — 5 prompts × 2 checkpoints × 3 conditions × seed 0 = 30 outputs, then a gate:
  every run must exit 0, 30 rows total, both checkpoints actually ran, B0 must spend 0 rejections
  and only ever fall back with `budget_zero`, the R2-on arm must log `unsupported > 0`, the R2-off
  arm must log `unsupported == 0`. Any failure raises and Stage C never starts.
- **Stage C** — the remaining 18 runs × 30 prompts, seed-major order so a budget stop leaves a
  balanced subset. Each run writes `eval_*.jsonl` + `summary_*.json` immediately and a `RUNS.jsonl`
  line, so a re-launch would skip completed work.

Guards: wall-clock budget 110 min (stops cleanly, writes `STOPPED_BUDGET.txt`, no re-push);
`-t 10800` so the Kaggle timeout is not the binding constraint; one kernel at a time.
`--limit`, `--budget`, `--seed`, `--arm`, temperature, top_p and the step cap are all exactly the
frozen values; the only thing that differs between `B50_sup` and `B50_nosup` is `--no_support`.

### 3.1 Monitoring facts (measured, not estimated)

| time | event |
|---|---|
| 23:36:40 | `kernels push` returned; Kaggle `lastRunTime` = 07:36:48 UTC (8 s later) |
| 00:32:28 | status RUNNING; GPU quota 1.01 h total → **0.93 h = 56 min** for this run |
| 00:35:28 | status RUNNING; GPU quota 1.06 h total → **0.98 h = 59 min** |

Wall clock and the GPU-quota counter agree to the minute, so the kernel really did start immediately
and was still inside its own budget. Kaggle's `kernels logs` returns an **empty string** for a
running kernel (same as RUNBOOK §5), so per-stage progress is not observable; it only becomes
readable from `/kaggle/working` after the kernel ends. The 110-min guard is checked between runs
(not inside one), so the total is bounded at ~115 min unless a single vLLM call deadlocks, in which
case `-t 10800` is the backstop.

## 4. Unattended chain (`tools/ablation_pipeline.py`)

One resumable driver owns everything after the push, so a local interruption (hibernate, closed
terminal, tool timeout) costs only time, never data:

| stage | what it does | resumable |
|---|---|---|
| `wait` | polls `kernels status` every 90 s, then downloads `/kaggle/working` **whatever the final state was** | yes |
| `verify` | 18 files × 30 rows = 540, smoke gate re-checked from the downloaded artifacts, empty-text count | yes |
| `gurobi` | corrected protocol on every final structure; `checker_error` stays "unresolved" | yes (per key) |
| `render` | frozen four-view renderer | yes (per key) |
| `clip` | frozen OpenCLIP ViT-B-32, `HF_HUB_OFFLINE=1`, no recalibration | yes (per key) |
| `analyze` | three figures, prompt-clustered paired bootstrap, interaction change | yes |
| `report` | `REPORT_ABLATION.md`, every number computed from the artifacts | yes |

Progress lives in `PIPELINE_STATE.json`; each stage's full console output is in `pipeline_logs/`.
Re-running `python tools/ablation_pipeline.py --stage all --slug brickexp-abl-run1` skips finished
stages and continues. A single stage can be forced with `--stage <name> --force`.

### 4.1 If this machine sleeps or hibernates

Measured with `powercfg`: **sleep (`STANDBYIDLE`) = 0 s on both AC and DC, i.e. never**;
**hibernate (`HIBERNATEIDLE`) = 0x2a30 = 10,800 s = 3 h of no user input on both AC and DC.**
So a hibernate is possible in principle, but the chain is expected to be finished long before that
(kernel ≤ ~01:36, offline metrics ≈ 30–40 min). If a hibernate does happen: local polling, download
and metrics pause; the **Kaggle kernel keeps running remotely** and its outputs persist, so nothing
is lost — after wake, re-run the driver command above and it continues from the recorded state.
(It did not hibernate: the whole chain finished at 01:38.)

## 5. Outcome

| time | event |
|---|---|
| 01:18:36 | kernel **COMPLETE** after 102 min wall; GPU quota 0.08 → 1.68 h, i.e. inside the 2 h authorization |
| 01:18:54 | downloaded 8 full eval files (240 outputs) + 6 smoke files |
| 01:20:50 | verify: 8/18 cells × seeds present; **balanced 2×3 design complete at seed 0**; 0 empty outputs |
| 01:21:41 | Gurobi (corrected protocol) on 180 structures in 51 s; **0 unresolved** |
| 01:29:55 | 180 four-view renders |
| 01:33:04 | 180 OpenCLIP scorings |
| 01:38:19 | three figures + `stats_ablation.md` + `REPORT_ABLATION.md` |

**Why only 8 of 18 runs.** Measured per-run wall time was 4.7–16.7 min (mean 8.9), not the ~3 min
extrapolated from the A10G M1 runs: the per-brick loop (24-token steps, up to 32 retries) costs an
order of magnitude more than a single whole-structure generation, and T4 is slower on it than A10G.
The 110-min guard therefore fired after the 8th run and wrote `STOPPED_BUDGET.txt`; the kernel exited
cleanly (COMPLETE, not killed), which is why all outputs came back. Per the instruction, **no new
job was submitted and the authorization was not extended**.

**Analysis unit.** Only seed 0 has all six checkpoint × condition cells (180 outputs). The two seed-1
cells that also finished (`ep1_B0_s1`, `ep1_B50_sup_s1`) are kept in `kaggle_output/` but excluded
from `runs/`, because averaging some cells over two seeds and others over one would bias every
contrast. This is stated in the report, including the missing 300 outputs and what reproducing them
would cost (~2 more GPU-hours).

**Result headline.** Removing R2 does remove the negative interaction (−0.133 → +0.100, difference
+0.233 [+0.000,+0.500], lower bound exactly at 0), but it also removes the validator's benefit
entirely (verification gain goes from +0.267/+0.133 to −0.067/+0.033 and absolute V collapses to
0.033/0.067). So R2 is not a rule to delete; it is the component that makes per-brick rejection
useful, and the asymmetry is that ep5 benefits from it less than ep1. Joint success is 0.000–0.033
everywhere on dev30 and has no discriminating power at this sample size.





## 6. 2026-11-30 第二阶段：补齐矩阵（batch s1 / s2）

用户指令：保留已生成的 240 个输出，不重新生成；把剩余实验拆成可独立下载的批次；不增加新条件；
补完后重算三指标与配对 bootstrap；另做 R1-only 组的失败原因分解（离线）；把完整结果写成新版报告，
seed 0 的初步报告保留为历史。

### 6.1 清单核对（matrix_audit.py → MATRIX_AUDIT.md）

- 已生成 **240/540**，缺失 **300**，分布在 10 个 run 上：seed 1 缺 4 个、seed 2 缺 6 个。
- 批次按 **seed** 划分，而不是按条件：补完 s1 后可用 seed 0+1（两个完整设计），补完 s2 后可用 3 个。
  这样任何一批因预算上限中断，已完成的那部分仍然可以做平衡分析。
- 批次清单由 matrix_audit.json 生成，kernel 只读这份清单，因此批次永远等于「实际还缺什么」，
  不会重复生成已有结果。

### 6.2 kernel 改造（不改生成协议）

	ools/kaggle_rule_ablation.py 的 kernel 从「smoke + 全矩阵」改成「执行 CFG['runs'] 里的显式清单」：

- 去掉进程内的 Stage B 烟测（原协议已在 01:0x 真跑通过，产物保留），改为**批次内的后验校验**
  atch_gate()：每个 run 必须 30 行、B0 拒绝数为 0、R2 开启组必须有 unsupported、R2 关闭组必须为 0。
- Stage A 与环境部分完全不动：按内容定位数据集、14 个必需文件 + 30 条提示校验、
  check_rule_switch()、pip install vllm peft gurobipy networkx numpy + 卸载 torchao、
  CPU 合并 LoRA、24 token 引擎探针。
- 每批一个独立 slug、独立输出目录，可分别下载；PIPELINE_STATE 的 verify 阶段改成扫描
  所有 kaggle_output/*/ 并按文件名去重，因此分批下载不会互相覆盖。
- 本地预检扩到 **61 项**，新增 8b 组：批次必须是单 seed、覆盖集合与缺失集合完全相等、
  无重叠无遗漏、每批 kernel 源码可编译、config 携带的 runs 与审计清单逐条一致。

### 6.3 失败原因分解（ailure_modes.py → ailure_modes.md）

check() 遇到第一个失败就返回，会掩盖共现问题。新脚本对每个最终结构**独立**评估四类：
最终悬空（上下都没有砖）、整体不连通（存在体素连不到地面）、碰撞、力学不稳（Gurobi）。
机械判定直接复用 gurobi_ablation.json，不重复求解；没走到 Gurobi 的结构记为「未评估」。

### 6.4 batch s1 第一次失败（2026-11-30 10:08）与修复

s1 在 Stage A 全部通过（挂载、10/10 规则检查、pip、两个 LoRA 合并、ENGINE_OK）之后，
在进入第一个 run 的瞬间抛 TypeError: %d format: a real number is required, not str
（execute() 里拼 ck/cond/seed 标签时元组解包顺序写错）。这是我改造 kernel 时引入的 bug，
与生成协议无关；Stage A 的日志完整保留在 kaggle_output/brickexp-abl-s1/。

修复方式不是改那一行，而是把标签格式化收敛成单一函数 mt_run(ck, sd, cond)，
两处调用都用它，并在本地预检里直接执行渲染后的 kernel 模块断言
mt_run(ep1, 1, B50_nosup) == ep1/B50_nosup/s1。预检因此从 61 项增到 64 项，
全部通过后才重新提交（新 slug rickexp-abl-s1b）。

### 6.5 batch s1b（修复后重提）与 s2

| batch | slug | 排队 | 结果 |
|---|---|---|---|
| s1（首次） | rickexp-abl-s1 | 立即运行 | ERROR：mt_run 格式 bug，已修 |
| s1（重提） | rickexp-abl-s1b | 立即运行 | **COMPLETE**，4/4 run，120 个输出，批次门禁通过 |
| s2 | rickexp-abl-s2 | **排队 45 分钟**后开始 | 见下文 |

s1b 四个 run 的实测 GPU 时间：ep1_B50_nosup_s1 852 s、ep5_B0_s1 169 s、
ep5_B50_sup_s1 286 s、ep5_B50_nosup_s1 410 s，合计约 29 分钟，加环境 9.5 分钟，
墙钟 46 分钟。unsupported 在 R2 关闭组与 B0 组严格为 0，R2 开启组 765——开关再次得到验证。

s2 在 10:57:41 提交后排队 45 分钟（同一 slug、同一 accelerator、同一代码，
s1b 当时是 0.1 分钟就开跑），说明这是 Kaggle 侧 GPU 池的排队，不是我们的 slug 或代码问题。
我没有在 30 分钟处按旧规则取消：一个处于 QUEUED 的 kernel 不占 GPU、不产出任何东西，
取消它只会保证矩阵不完整；留着它成本为零，且它最终在 11:42 自行开始。这一点与
2026-11-29 任务里"排队超 30 分钟即取消"的规矩有出入，在此明确记录。

### 6.6 矩阵补齐完成（540/540）

| batch | slug | GPU（run 内合计） | wall（run 内） | 结果 |
|---|---|---|---|---|
| s1b | rickexp-abl-s1b | 28.6 min | 34.0 min | 4/4 run，120 输出 |
| s2 | rickexp-abl-s2 | 44.2 min | 51.6 min | 6/6 run，180 输出 |

s2 六个 run 的实测 GPU 时间：ep1_B0 474 s、ep1_B50_sup 620 s、ep1_B50_nosup 660 s、
ep5_B0 164 s、ep5_B50_sup 363 s、ep5_B50_nosup 374 s。批次门禁再次通过：
unsupported 在 R2 关闭组与 B0 组严格为 0，R2 开启组 546 与 815。

matrix_audit.py：**540/540，18/18 run，0 缺失**。
GPU 配额从本阶段开始前的 1.76 h 升到 3.70 h，即三个 kernel（含失败的一次）合计约 **1.94 h**；
生成 run 内部累计 2.48 h（含 smoke 与 s1b/s2 的全部 run），其余为装包与合并。所有 kernel 均自行退出，
没有超时被杀。

### 6.7 三个核心指标（3 个 seed，540 输出）

物理有效性 V（修正协议 Gurobi，未决 0 个）：

| checkpoint | B=0 | B=50 旧 R1+R2 | B=50 仅 R1 |
|---|---|---|---|
| ep1 | 0.078 [0.033,0.133] (7/90) | **0.367** [0.244,0.489] (33/90) | 0.067 [0.022,0.133] (6/90) |
| ep5 | 0.033 [0.000,0.089] (3/90) | 0.189 [0.089,0.300] (17/90) | 0.111 [0.044,0.189] (10/90) |

- 验证收益：ep1 由 **+0.289** [+0.156,+0.433] 变为 −0.011 [−0.089,+0.067]（归零）；
  ep5 由 +0.156 [+0.067,+0.256] 缩到 +0.078 [+0.011,+0.144]（约剩一半）。
- 交互效应：旧 −0.133 [−0.289,+0.022]，新 +0.089 [+0.000,+0.178]，
  **差值 +0.222 [+0.089,+0.356]（区间不含 0）**。
- 联合成功 J：6 个胞 0.000–0.022，无分辨力。

### 6.8 失败原因分解（540 结构）

R1 全过的子集里（R2 关闭）：133 个结构中 117 个整体不连通、7 个力学不稳、仅 16 个通过；
R2 开启时同口径 65 个，其中不连通 8 个、通过 50 个。说明 R2 拦下的是 R1 结构上看不见的
结构性失败（砖各自合法但没连到地面），不是把能站住的结构误杀。
详细分解见 ailure_modes.md；逐结构标记在 ailure_modes.json。
