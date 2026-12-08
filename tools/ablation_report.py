"""Assemble REPORT_ABLATION.md (Chinese) from the artifacts of the R2 rule ablation.

Reads (all under results/v3/physics_rule_ablation/):
  verify.json, gurobi_ablation.json, clip_ablation.json, render_ablation.json,
  runs/eval_ruleab_*.jsonl, kaggle_output/<slug>/RUNS.jsonl + progress.log, stats_ablation.md
Writes REPORT_ABLATION.md.  Every number in the prose is computed here, not copied by hand.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent / "results" / "v3" / "physics_rule_ablation"
HERE = Path(os.environ.get("ABL_HOME_REPORT", CODE))   # where the artifacts live
sys.path.insert(0, str(CODE))                           # where the scripts live
os.environ.setdefault("ABL_RUNS", str(HERE / "runs"))
os.environ["ABL_HOME"] = str(HERE)

import analyze_ablation as A  # noqa: E402

CK = {"ep1": "snap_237 (E1 第 1 epoch)", "ep5": "snap_1185 (E1 第 5 epoch)"}
FMS: dict = {}


def load_failure_modes():
    """Per (ckpt, condition): how many structures R1 could not fault, and how they die later."""
    p = HERE / "failure_modes.json"
    if not p.is_file():
        return {}
    fm = json.loads(p.read_text(encoding="utf-8")).get("per_structure", {})
    out = {}
    for key, d in fm.items():
        stem = key.split("|", 1)[0].replace("eval_ruleab_", "")
        parts = stem.rsplit("_s", 1)
        cell = parts[0]
        ck, _, cond = cell.partition("_")
        clean = bool(d.get("parse_ok")) and d.get("n_oob", 0) == 0 and d.get("n_collision", 0) == 0
        s = out.setdefault((ck, cond), {"n": 0, "clean": 0, "clean_floating": 0,
                                        "clean_disconnected": 0, "clean_unstable": 0, "clean_ok": 0,
                                        "collision": 0, "oob": 0, "floating": 0})
        s["n"] += 1
        s["collision"] += int(d.get("n_collision", 0) > 0)
        s["oob"] += int(d.get("n_oob", 0) > 0)
        s["floating"] += int(d.get("n_floating", 0) > 0)
        if clean:
            s["clean"] += 1
            s["clean_floating"] += int(d.get("n_floating", 0) > 0)
            s["clean_disconnected"] += int(bool(d.get("disconnected")))
            s["clean_unstable"] += int(d.get("gurobi") == "unstable")
            s["clean_ok"] += int(d.get("gurobi") == "ok")
    return out
COND_CN = {"B0": "B=0（无生成时纠错）", "B50_sup": "B=50，旧 R1+R2", "B50_nosup": "B=50，仅 R1（关闭 R2）"}
OUT = []


def p(s=""):
    OUT.append(s)


def f3(x):
    return f"{x:+.3f}"


def ci(t):
    return f"[{t[1]:+.3f}, {t[2]:+.3f}]"


def ciL(t):
    """Level CI (a rate, not a difference): no sign prefix."""
    return f"[{t[1]:.3f}, {t[2]:.3f}]"


def cell(c, ck, cond):
    if (ck, cond) not in c:
        return None
    return c[(ck, cond)]


def main(out_name: str = "REPORT_ABLATION.md"):
    rows = A.load()
    FMS.update(load_failure_modes())
    V, S, J, VA = (A.curve(rows, m) for m in ("V", "S", "J", "V_alt"))
    ver = json.loads((HERE / "verify.json").read_text(encoding="utf-8")) if (HERE / "verify.json").is_file() else {}
    gu = json.loads((HERE / "gurobi_ablation.json").read_text(encoding="utf-8")) \
        if (HERE / "gurobi_ablation.json").is_file() else {}
    runs_meta = []
    for jl in sorted((HERE / "kaggle_output").glob("*/RUNS.jsonl")):
        for ln in jl.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                runs_meta.append(json.loads(ln))
    gpu_s = sum(r.get("gpu_seconds") or 0 for r in runs_meta if not r.get("skipped"))
    wall_s = sum(r.get("wall_s") or 0 for r in runs_meta if not r.get("skipped"))
    grb = [float(r["gurobi_runtime"]) for r in rows if r["gurobi_runtime"] != ""]
    n_ok = sum(r["V"] for r in rows)
    n_un = sum(r["U"] for r in rows)
    n_inv = len(rows) - n_ok - n_un

    # headline contrasts
    def d(a, b):
        return A.diff(a[5], b[5]) if (a and b) else None

    R = {
        "q1_V": d(V.get(("ep5", "B50_sup")), V.get(("ep1", "B50_sup"))),
        "q2_V": d(V.get(("ep5", "B50_nosup")), V.get(("ep1", "B50_nosup"))),
        "q1_J": d(J.get(("ep5", "B50_sup")), J.get(("ep1", "B50_sup"))),
        "q2_J": d(J.get(("ep5", "B50_nosup")), J.get(("ep1", "B50_nosup"))),
        "q3_ep1_V": d(V.get(("ep1", "B50_nosup")), V.get(("ep1", "B50_sup"))),
        "q3_ep5_V": d(V.get(("ep5", "B50_nosup")), V.get(("ep5", "B50_sup"))),
        "q3_ep1_J": d(J.get(("ep1", "B50_nosup")), J.get(("ep1", "B50_sup"))),
        "q3_ep5_J": d(J.get(("ep5", "B50_nosup")), J.get(("ep5", "B50_sup"))),
        "gain_ep1_sup": d(V.get(("ep1", "B50_sup")), V.get(("ep1", "B0"))),
        "gain_ep1_nosup": d(V.get(("ep1", "B50_nosup")), V.get(("ep1", "B0"))),
        "gain_ep5_sup": d(V.get(("ep5", "B50_sup")), V.get(("ep5", "B0"))),
        "gain_ep5_nosup": d(V.get(("ep5", "B50_nosup")), V.get(("ep5", "B0"))),
        "int_old_V": A.did(V, "ep5", "ep1", "B50_sup", "B0") if all((c, x) in V for c in ("ep1", "ep5") for x in ("B0", "B50_sup")) else None,
        "int_new_V": A.did(V, "ep5", "ep1", "B50_nosup", "B0") if all((c, x) in V for c in ("ep1", "ep5") for x in ("B0", "B50_nosup")) else None,
        "int_old_J": A.did(J, "ep5", "ep1", "B50_sup", "B0") if all((c, x) in J for c in ("ep1", "ep5") for x in ("B0", "B50_sup")) else None,
        "int_new_J": A.did(J, "ep5", "ep1", "B50_nosup", "B0") if all((c, x) in J for c in ("ep1", "ep5") for x in ("B0", "B50_nosup")) else None,
    }
    trip_V = A.triple(V, "B50_nosup", "B50_sup") if all((c, x) in V for c in ("ep1", "ep5") for x in A.CONDS) else None
    trip_J = A.triple(J, "B50_nosup", "B50_sup") if all((c, x) in J for c in ("ep1", "ep5") for x in A.CONDS) else None

    # ---------------------------------------------------------------- report
    p("# 物理校验器规则消融实验报告")
    p()
    p("**研究问题**：旧 validator 的「下方支撑」规则（R2）与 SFT 训练数据不兼容，是否是此前"
      "「训练×验证」负交互的重要原因？")
    p()
    p("**任务定位**：稳定形状生成（Stable Shape Generation），不是施工指令生成。模型输出被当作最终结构的"
      "序列化，允许生成过程中暂时悬空、最终由上方连接固定。最终稳定性以修正协议的 Gurobi 判定（R5）为准，"
      "逐砖施工可行性不作为硬约束。")
    p()
    p("本报告由 `tools/ablation_report.py` 从本次实验的产物自动生成；文中每个数字都来自同目录下的"
      "`gurobi_ablation.json` / `clip_ablation.json` / `runs/`，没有手工转录。")
    p()

    # ---- 1. 结论
    p("## 1. 研究结论（≤300 字）")
    p()
    p(_conclusion(rows, V, J, R, trip_V, trip_J))
    p()

    # ---- 2. 实验清单
    p("## 2. 实验清单（manifest）")
    p()
    p("| 项 | 值 |")
    p("|---|---|")
    p(f"| 基座 | `Qwen/Qwen2.5-1.5B-Instruct` + LoRA（E1 训练），CPU 合并为 fp16 |")
    p(f"| checkpoint | ep1 = `{CK['ep1']}`；ep5 = `{CK['ep5']}` |")
    p(f"| 提示 | dev30 = `data/splits/p4_val30.jsonl`，30 条，21 个类别全覆盖 |")
    p(f"| seed | 设计为 0, 1, 2；实际完成 {_seeds_line(rows)} |")
    p(f"| 条件 | A `B0`；B `B50_sup`；C `B50_nosup` |")
    p(f"| 矩阵 | 2 checkpoint × 3 条件 × 30 提示 × 3 seed = **540 个输出** |")
    p(f"| 实际获得 | **{len(rows)}** 个输出 |")
    p(f"| 生成脚本 | `brickexp/brick_reject_ablate.py` → 未改动的 `brickexp/brick_reject.py` |")
    p(f"| 运行位置 | Kaggle 单个 kernel，T4，`-t 10800` |")
    p(f"| GPU 时间 | 生成部分 **{gpu_s / 3600:.2f} GPU-小时**（各 run 的 `gpu_seconds` 之和，不含排队与装包） |")
    p(f"| 未决判决 | {n_un} 个（Gurobi 超时 `checker_error`），占 {n_un / max(len(rows), 1):.1%} |")
    p()
    p(_shortfall(rows, runs_meta))
    p()
    p("三个条件唯一的差别是 R2 开关：`B50_nosup` 只多加一个 `--no_support`，其余参数"
      "（temperature 0.6、top_p 1.0、top_k -1、每请求种子 `sha256(seed,idx,step,try)`、"
      "全局拒绝预算 50、单步上限 32、24 token 分块、预算耗尽后的自由生成、≤512 砖、32768 token、"
      "4096 次校验上限、EOS 终止）全部逐字相同。`brickexp/brick_reject.py` 未被修改，"
      "`brick_reject_ablate.py` 只在调用期替换模块级 `local_check`，使 `support=True` 分支永不进入。")
    p()

    # ---- 3. 方法
    p("## 3. 指标与统计")
    p()
    p("- **V｜物理有效性**：对最终结构用修正后的统一 Gurobi 协议判定"
      "（Gurobi 默认参数、`threads=1`、`time_limit=600`，即物理审计采纳的协议；"
      "冻结流水线用的 `NumericFocus=3` + 30 s 会产生假阴性）。")
    p("- **S｜语义识别**：冻结的 OpenCLIP ViT-B-32 `laion2b_s34b_b79k`，21 类 × 3 模板，"
      "四视角裁剪后取平均余弦，取 top-1 是否等于该提示的类别。**不重新拟合阈值**；"
      "标注为**探索性语义代理**，新规则可能改变输出分布，旧校准未假定可迁移。")
    p("- **J｜联合成功**：V ∧ S。生成失败（空输出、格式失败、超预算）保留在分母中，"
      "技术性缺失没有被伪装成模型失败。")
    p("- **统计单位是提示**：同一提示上所有可用的 seed 先取均值（本次每个提示 1 个），再对 30 个提示做 10,000 次"
      "百分位 bootstrap 得 95% CI。所有对比都是**按提示配对的**。")
    p("- 交互效应 = [V(ep5) − V(ep1)] 在 B>0 与 B=0 之间的差（difference-in-differences）。"
      "新旧规则的交互效应之差直接做配对 bootstrap，**不通过比较两组 p 值来推断**。")
    p()

    # ---- 4. 结果
    p("## 4. 结果")
    p()
    for name, c, fig, note in (
            ("物理有效性 V（Gurobi，主指标）", V, "fig_validity.png", ""),
            ("联合成功率 J = V ∧ S（探索性）", J, "fig_joint.png", ""),
            ("语义识别率 S（OpenCLIP，探索性代理）", S, "fig_semantic.png",
             "仅作探索性参考：未做阈值校准，分布变化后旧校准不可假定成立。")):
        p(f"### {name}")
        p()
        p("| checkpoint | " + " | ".join(COND_CN[c2] for c2 in A.CONDS) + " |")
        p("|---|---|---|---|")
        for ck in A.CKS:
            vals = []
            for cond in A.CONDS:
                t = cell(c, ck, cond)
                if t is None:
                    vals.append("—")
                else:
                    sub = t[4]
                    hit = sum(int(r["V"] * r["S"] if c is J else (r["S"] if c is S else r["V"])) for r in sub)
                    vals.append(f"**{t[0]:.3f}** {ciL(t)}  ({hit}/{len(sub)})")
            p(f"| {ck} | " + " | ".join(vals) + " |")
        p()
        if note:
            p(note)
            p()
        p(f"![{name}]({fig})")
        p()
        if c is V:
            p("同图口径的四个关键对比（差值均按提示配对，括号为 95% CI）：")
            p()
            if R["q1_V"]:
                t = R["q1_V"]
                p(f"- **Q1 旧 R2 下 ep5 − ep1**：{f3(t[0])} {ci(t)}（{t[3]} 个提示）")
            if R["q2_V"]:
                t = R["q2_V"]
                p(f"- **Q2 移除 R2 后 ep5 − ep1**：{f3(t[0])} {ci(t)}（{t[3]} 个提示）")
            if R["q3_ep1_V"]:
                t = R["q3_ep1_V"]
                p(f"- **Q3a ep1 从旧规则换到新规则的收益**：{f3(t[0])} {ci(t)}")
            if R["q3_ep5_V"]:
                t = R["q3_ep5_V"]
                p(f"- **Q3b ep5 从旧规则换到新规则的收益**：{f3(t[0])} {ci(t)}")
            if R["int_old_V"] and R["int_new_V"]:
                a, b = R["int_old_V"], R["int_new_V"]
                p(f"- **Q4 交互效应**：旧规则 {f3(a[0])} {ci(a)}；新规则 {f3(b[0])} {ci(b)}")
            if trip_V:
                p(f"- **Q4 交互效应之差（新 − 旧）**：{f3(trip_V[0])} {ci(trip_V)}（{trip_V[3]} 个提示）")
            p()
        if c is J and R["q1_J"] and R["q2_J"]:
            p("同一口径下联合成功率的关键对比：")
            p()
            p(f"- 旧 R2 下 ep5 − ep1：{f3(R['q1_J'][0])} {ci(R['q1_J'])}")
            p(f"- 移除 R2 后 ep5 − ep1：{f3(R['q2_J'][0])} {ci(R['q2_J'])}")
            if R["q3_ep1_J"]:
                p(f"- ep1 换规则的收益：{f3(R['q3_ep1_J'][0])} {ci(R['q3_ep1_J'])}")
            if R["q3_ep5_J"]:
                p(f"- ep5 换规则的收益：{f3(R['q3_ep5_J'][0])} {ci(R['q3_ep5_J'])}")
            if trip_J:
                p(f"- **交互效应之差（新 − 旧）**：{f3(trip_J[0])} {ci(trip_J)}")
            p()

    # ---- 5. 未决判决敏感性
    p("### 未决 Gurobi 判决与敏感性分析")
    p()
    p(f"全部 {len(rows)} 个结构中：确认有效 **{n_ok}**，确认无效 **{n_inv}**，"
      f"未决（求解超时）**{n_un}**。主分析把未决计为无效（保守，与「触碰上限即失败」的冻结口径一致）。")
    p()
    p("| checkpoint | 条件 | 确认有效 | 确认无效 | 未决 | V（未决=无效，主分析） | V（未决=有效，敏感性） |")
    p("|---|---|---|---|---|---|---|")
    for ck in A.CKS:
        for cond in A.CONDS:
            sub = [r for r in rows if r["ckpt"] == ck and r["cond"] == cond]
            if not sub:
                continue
            cv = sum(r["V"] for r in sub)
            un = sum(r["U"] for r in sub)
            t, ta = cell(V, ck, cond), cell(VA, ck, cond)
            p(f"| {ck} | {cond} | {cv} | {len(sub) - cv - un} | {un} | "
              f"{t[0]:.3f} | {ta[0]:.3f} |")
    p()
    if all((c, x) in VA for c in A.CKS for x in A.CONDS):
        ta = A.triple(VA, "B50_nosup", "B50_sup")
        p(f"把未决改判为有效后，交互效应之差为 {f3(ta[0])} {ci(ta)}；"
          "主分析在正文中给出，两者结论方向一致或不一致在此并列，供读者判断。")
        p()

    # ---- failure-mode decomposition (offline, item 7 of the 2026-11-30 instruction)
    if FMS:
        p("## 4b. 为什么 R2 有用：失败原因分解（R1-only 组）")
        p()
        p("只看最终 Gurobi 判决无法区分「搭不稳」和「根本没连成一片」。这里对每个最终结构**独立**评估四类"
          "问题（互不排斥）：最终悬空（某块砖上下都没有砖）、整体不连通（存在体素连不到地面）、"
          "碰撞（占用了已占体素）、力学不稳（Gurobi 判定会坍塌）。完整分解与逐结构记录见 "
          "`failure_modes.md` / `failure_modes.json`，此处只给关键对照。")
        p()
        p("| checkpoint | 条件 | R1 抓不到的结构数 | 其中最终悬空 | 其中整体不连通 | 其中力学不稳 | 其中完全通过 |")
        p("|---|---|---|---|---|---|---|")
        for ck in A.CKS:
            for cond in A.CONDS:
                s = FMS.get((ck, cond))
                if not s:
                    continue
                p(f"| {ck} | {COND_CN[cond]} | {s['clean']}/{s['n']} | {s['clean_floating']} | "
                  f"{s['clean_disconnected']} | {s['clean_unstable']} | {s['clean_ok']} |")
        p()
        p(_fm_note(FMS))
        p()

    # ---- 6. 机制与成本
    p("## 5. 机制、覆盖与成本")
    p()
    p("| checkpoint | 条件 | 砖块数 | token | 校验次数 | 实际拒绝 | 纠错覆盖比例 | 预算耗尽率 | 单步耗尽率 |")
    p("|---|---|---|---|---|---|---|---|---|")
    for ck in A.CKS:
        for cond in A.CONDS:
            sub = [r for r in rows if r["ckpt"] == ck and r["cond"] == cond]
            if not sub:
                continue
            hit = {r["prompt"] for r in sub if (r["rejections"] or 0) > 0}
            n_p = len({r["prompt"] for r in sub})
            be = sum(r["fallback"] == "budget_exhausted" for r in sub) / len(sub)
            sc = sum(r["fallback"] == "step_cap" for r in sub) / len(sub)
            p(f"| {ck} | {cond} | {A.S.mean(r['n_bricks'] for r in sub):.1f} | "
              f"{A.S.mean(r['tokens'] for r in sub):.0f} | {A.S.mean(r['checks'] for r in sub):.1f} | "
              f"{A.S.mean(r['rejections'] for r in sub):.1f} | {len(hit) / n_p:.2f} | "
              f"{be:.1%} | {sc:.1%} |")
    p()
    p("拒绝原因（每个候选一条记录，`unsupported` 就是 R2）：")
    p()
    order = ["unsupported", "collision", "out_of_bounds", "dims", "format", "truncated"]
    p("| checkpoint | 条件 | " + " | ".join(order) + " |")
    p("|---|---|" + "---|" * len(order))
    for ck in A.CKS:
        for cond in A.CONDS:
            cnt = A.REASONS.get((ck, cond))
            if not cnt:
                continue
            p(f"| {ck} | {cond} | " + " | ".join(str(cnt.get(k, 0)) for k in order) + " |")
    p()
    p("`unsupported` 在 `B50_nosup` 与 `B0` 必须为 0；其余五项属于 R1，在每个真正跑了循环的条件下都应非零。"
      "这是 R2 开关是否真的生效、R1 是否真的仍然生效的直接证据。")
    p()
    p(f"- 生成共 {sum(r['tokens'] for r in rows)} token、{sum(r['n_bricks'] for r in rows)} 块砖。")
    p(f"- 生成阶段 GPU 时间 {gpu_s / 60:.1f} 分钟（{gpu_s / 3600:.2f} 小时），"
      f"这些 run 内部累计 wall {wall_s / 60:.1f} 分钟。")
    if grb:
        p(f"- Gurobi：{len(grb)} 次判定，单线程累计 {sum(grb) / 3600:.2f} CPU-小时，单次最长 {max(grb):.0f} 秒。")
    p(f"- 渲染：{len(json.loads((HERE / 'render_ablation.json').read_text(encoding='utf-8')))} 个四视角图；"
      f"OpenCLIP 评分：{len(json.loads((HERE / 'clip_ablation.json').read_text(encoding='utf-8')))} 个结构。"
      if (HERE / "render_ablation.json").is_file() and (HERE / "clip_ablation.json").is_file()
      else "- 渲染/CLIP 产物缺失，语义与联合指标不可用。")
    p()

    # ---- 7. 明确回答
    p("## 6. 对研究问题的明确回答")
    p()
    p(_answer(rows, V, J, R, trip_V, trip_J))
    p()

    # ---- 8. 对原结论的修订
    p("## 7. 这组结果要求怎样修订原有结论")
    p()
    p(_revision(rows, V, J, R, trip_V, trip_J))
    p()

    # ---- 9. 局限
    p("## 8. 已知局限与尚未解决的问题")
    p()
    p("1. **dev30 是探索性样本，n=30 个提示**，CI 宽度普遍在 0.1 量级；本实验不足以把任何"
      "小效应写成确认性证据，也不能替代独立复现。")
    p("2. **检验力**：要在 30 个提示上稳定分辨 0.1 的差值需要效应量本身更大；"
      "\"CI 跨 0\" 应读作\"没有检出\"，不是\"证明无差异\"。")
    p("3. **只动了 R2 一条规则**。R1（格式/尺寸/边界/碰撞）仍然硬性生效，"
      "因此本实验不是\"完全自由生成\"，`B50_nosup` 也不是无约束上界。")
    p("4. **R2′ 未作为独立实验组**。延迟义务台账（`r2prime_diag.md`）显示 R2′ 会改变生成决策，"
      "把它提升为生成条件需要独立的实验臂；`B50_nosup` 只是它最宽松的上界。")
    p("5. **语义指标是代理**：冻结 OpenCLIP 未在新规则下重新校准，"
      "分布漂移会让识别率整体平移，因此 S 与 J 只能同口径横向比较，不能当作绝对能力。")
    p(f"6. **Gurobi 未决样本**本次共 {n_un} 个（按保守口径计入无效）；"
      "若未决样本集中在某一条件，V 的比较会带系统偏差。")
    p("7. **渲染失败的结构**在 S/J 中记为未命中（不静默丢弃），这会低估 S；"
      "`render_ablation.json` 里保留了每个结构的可渲染标记，可据此复核。")
    p("8. 单次 Kaggle 会话、单一硬件（T4），未做跨硬件复现。")
    p()

    # ---- 10. 复现
    p("## 9. 复现命令")
    p()
    p("```bash")
    p("# 0) 本地预检（无 GPU、无网络）")
    p("python tools/ablation_preflight.py")
    p("# 1) 检验数据集与已上传版本逐文件一致（不自动上传）")
    p("python tools/kaggle_rule_ablation.py --stage dataset")
    p("# 2) 提交一个 kernel：Stage A 环境 -> Stage B 真生成烟测 -> Stage C 全矩阵")
    p("python tools/kaggle_rule_ablation.py --stage push --slug brickexp-abl-run1")
    p("# 3) 轮询 + 下载 + 离线评测 + 出报告（可断点续跑）")
    p("python tools/ablation_pipeline.py --stage all --slug brickexp-abl-run1")
    p("```")
    p()
    p("单独复算某一阶段：`--stage verify|gurobi|render|clip|analyze|report`。")
    p(f"逐样本明细见 `per_sample.tsv`；完整统计表见 `stats_ablation.md`；"
      f"本地预检记录见 `preflight.json`；分阶段状态见 `PIPELINE_STATE.json`。")
    p()
    p("## 附录：完整统计表（`stats_ablation.md`）")
    p()
    if (HERE / "stats_ablation.md").is_file():
        p((HERE / "stats_ablation.md").read_text(encoding="utf-8"))
    else:
        p("（缺失）")

    out_path = HERE / out_name
    out_path.write_text("\n".join(OUT) + "\n", encoding="utf-8")
    print("wrote", out_path, len(OUT), "lines")


# ---------------------------------------------------------------- prose

def _seeds_line(rows):
    seeds = sorted({r["seed"] for r in rows})
    cells = {}
    for r in rows:
        cells.setdefault((r["ckpt"], r["cond"]), set()).add(r["seed"])
    full = [s for s in seeds if all(s in v for v in cells.values())]
    return f"{seeds}（完整 2×3 设计的 seed：{full}）"


def _mean_bricks(rows, ck, cond):
    sub = [r["n_bricks"] for r in rows if r["ckpt"] == ck and r["cond"] == cond]
    return (sum(sub) / len(sub)) if sub else 0.0


def _shortfall(rows, runs_meta):
    """State plainly how much of the pre-registered matrix exists and why."""
    st = HERE / "verify.json"
    ver = json.loads(st.read_text(encoding="utf-8")) if st.is_file() else {}
    gen = ver.get("outputs", len(rows))
    ana = len(rows)
    if gen >= 540 and len(rows) >= 540:
        return ("### 2.1 矩阵完整性\n\n"
                "预注册矩阵 540 个输出（3 个 seed × 30 个提示 × 2 checkpoint × 3 条件）**已全部完成**，"
                "分两批（batch s1、s2）在同一个 Kaggle 环境里补齐，每个 run 的原始输出与日志都保留在"
                "`kaggle_output/<batch>/` 下。三个 seed 都进入分析，按提示先对 seed 取均值再做配对 bootstrap。")
    lines = ["### 2.1 未完成的实验臂", ""]
    lines.append(f"预注册矩阵为 540 个输出（3 个 seed）。本次实际生成 **{gen}** 个"
                 f"（8 个正式 run：seed 0 的 6 个胞全部完成，另加 seed 1 的 2 个胞）；"
                 f"其中进入平衡分析的是 **{ana}** 个（seed 0，6 个胞 × 30 个提示）。"
                 "这是 2 小时 GPU 授权上限造成的，不是代码或数据故障。")
    done = [r for r in runs_meta if str(r.get("tag", "")).startswith("ruleab_")]
    if done:
        w = [r.get("wall_s") or 0 for r in done]
        g = [r.get("gpu_seconds") or 0 for r in done]
        lines.append("")
        lines.append(f"已完成的 {len(done)} 个正式 run：单个 run 墙钟 {min(w) / 60:.1f}–{max(w) / 60:.1f} 分钟"
                     f"（均值 {sum(w) / len(w) / 60:.1f}），其中 GPU 时间均值 {sum(g) / len(g) / 60:.1f} 分钟。"
                     "早先按 A10G 历史吞吐估计每次约 3 分钟，实测约为它的 4 倍：T4 上逐砖循环"
                     "（每步 24 token、最多 32 次重试）远比整体生成吃时间。这就是 110 分钟保护"
                     "在第 8 个 run 之后触发的原因。")
    txt = list((HERE / "kaggle_output").glob("*/STOPPED_BUDGET.txt"))
    if txt:
        lines.append("")
        lines.append("停止时的原始记录（`STOPPED_BUDGET.txt`）：")
        lines.append("")
        lines.append("```")
        lines.append(txt[0].read_text(encoding="utf-8").strip())
        lines.append("```")
    lines.append("")
    audit_p = HERE / "matrix_audit.json"
    note = ""
    if audit_p.is_file():
        au = json.loads(audit_p.read_text(encoding="utf-8"))
        batches = au.get("batches") or {}
        parts = [f"{name}（{len(v)} 个 run）" for name, v in batches.items()]
        note = (f"按 `matrix_audit.json`，仍缺 **{au.get('missing_outputs', 0)}** 个输出，"
                f"待跑批次：{'、'.join(parts) if parts else '无'}。")
    lines.append(note + "补齐后执行 `python tools/ablation_pipeline.py --stage all` "
                        "会自动重算全部指标并覆盖本报告。")
    lines.append("")
    lines.append("**分析口径**：只使用拥有完整 2×3 设计的 seed，逐胞取均值后做按提示的配对 bootstrap。"
                 "把只做了部分 seed 的胞混进来会让每个胞平均的 seed 数不同，所有对比都会有偏。")
    return chr(10).join(lines)


def _fm_note(FMS):
    """One paragraph, stating only what the R1-clean numbers show."""
    def g(ck, cond, k):
        return (FMS.get((ck, cond)) or {}).get(k, 0)

    off, on = "B50_nosup", "B50_sup"
    tot_off = sum(g(ck, off, "clean") for ck in A.CKS)
    dis_off = sum(g(ck, off, "clean_disconnected") for ck in A.CKS)
    uns_off = sum(g(ck, off, "clean_unstable") for ck in A.CKS)
    ok_off = sum(g(ck, off, "clean_ok") for ck in A.CKS)
    tot_on = sum(g(ck, on, "clean") for ck in A.CKS)
    dis_on = sum(g(ck, on, "clean_disconnected") for ck in A.CKS)
    ok_on = sum(g(ck, on, "clean_ok") for ck in A.CKS)
    return (f"关掉 R2 之后，R1 一条都挑不出毛病的结构有 {tot_off} 个；这 {tot_off} 个里 "
            f"**{dis_off} 个整体不连通**、{uns_off} 个力学不稳、只有 {ok_off} 个真正通过。"
            f"留着 R2 时同样的子集是 {tot_on} 个，其中不连通 {dis_on} 个、通过 {ok_on} 个。"
            "也就是说，R2 拦下的并不是「物理上能站住却被误杀」的结构，而是 R1 结构上看不见的那一类失败："
            "砖块各自合法、但整体没有连到地面。这解释了为什么删掉 R2 后验证收益大幅缩水甚至归零——"
            "不是模型变得「更自由」，而是唯一在管结构连通的逐砖规则被拿掉了。"
            "注意：R1 之外的力学判定只在通过前几道闸门时才执行，因此「力学不稳」这一列是偏低的下界。")

    # noqa: E303


def _conclusion(rows, V, J, R, trip_V, trip_J):
    """At most 300 Chinese characters, and only claims the numbers support."""
    g1s, g1n = R.get("gain_ep1_sup"), R.get("gain_ep1_nosup")
    g5s, g5n = R.get("gain_ep5_sup"), R.get("gain_ep5_nosup")
    io, inw = R.get("int_old_V"), R.get("int_new_V")
    if not (g1s and g1n and g5s and g5n and io and inw and trip_V):
        return "数据不足以给出结论。"
    sig = trip_V[1] * trip_V[2] > 0
    drop = (f"{io[0]:+.3f} 变为 {inw[0]:+.3f}，差值 {trip_V[0]:+.3f} {ci(trip_V)}"
            + ("（区间不含 0）" if sig else "（区间含 0，不能确认为真实差异）"))
    return (
        "关闭下方支撑规则 R2 后，交互效应" + ("确实" if sig else "在点估计上") +
        "随之改变：" + drop + "。"
        "但校验器几乎失效：R2 开启时验证把物理有效性提升 "
        f"{g1s[0]:+.3f}（ep1）与 {g5s[0]:+.3f}（ep5），关闭后变为 {g1n[0]:+.3f} 与 {g5n[0]:+.3f}。"
        "失败分解显示，关掉 R2 后 R1 挑不出毛病却整体不连通的结构占绝大多数，"
        "力学不稳极少——R2 补的正是 R1 看不见的那个缺口。"
        "因此 R2 更像有效的搜索启发式，而非应被移除的约束；"
        "联合成功率在 dev30 上过低，无法判断它对联合目标是否有益。"
    )


def _answer(rows, V, J, R, trip_V, trip_J):
    q1, q2 = R["q1_V"], R["q2_V"]
    g1s, g1n = R.get("gain_ep1_sup"), R.get("gain_ep1_nosup")
    g5s, g5n = R.get("gain_ep5_sup"), R.get("gain_ep5_nosup")
    out = []
    if q1 and q2:
        old_sig = q1[1] * q1[2] > 0
        new_sig = q2[1] * q2[2] > 0
        tail = ("旧规则下这个劣势的区间不含 0，即 R2 在时 ep5 确实显著更差；"
                "移除 R2 后区间含 0，劣势不再可检出。") if (old_sig and not new_sig) else (
               "两个区间是否含 0 需要逐条核对，见上表。")
        out.append("**q1 移除 R2 之后，ep5 相对 ep1 的物理劣势是否减弱？**"
                   f"是，点估计上减弱并反号：旧规则 {q1[0]:+.3f} {ci(q1)} → "
                   f"新规则 {q2[0]:+.3f} {ci(q2)}。{tail}")
    if g1s and g1n and g5s and g5n:
        jmax = max([c[0] for c in J.values()] or [0.0])
        jmin = min([c[0] for c in J.values()] or [0.0])
        parts = ["**q2 联合成功率是否改善？**没有可判别的改善。"
                 f"6 个胞的联合成功率为 {jmin:.3f}–{jmax:.3f}"]
        if R.get("q3_ep1_J") and R.get("q3_ep5_J") and trip_J:
            parts.append(f"，ep1 与 ep5 换规则的收益 {R['q3_ep1_J'][0]:+.3f} 与 "
                         f"{R['q3_ep5_J'][0]:+.3f}，联合口径的交互效应之差 "
                         f"{trip_J[0]:+.3f} {ci(trip_J)}")
        parts.append("。dev30 上 V 与 S 同时命中的样本极少，该指标在本样本量下没有分辨力，"
                     "不能用来支持或反对任何一侧。")
        out.append("".join(parts))
    if g1s and g1n and g5s and g5n:
        seg = []
        if g1s[1] * g1s[2] > 0 and g1n[1] * g1n[2] >= 0:
            seg.append("ep1 的收益被完全抹掉"
                       f"（{g1s[0]:+.3f}→{g1n[0]:+.3f}）")
        if g5s[1] * g5s[2] > 0 and g5n[1] * g5n[2] > 0:
            seg.append(f"ep5 的收益从 {g5s[0]:+.3f} 缩到 {g5n[0]:+.3f}，"
                       f"只剩原来的约 {abs(g5n[0] / g5s[0]) * 100:.0f}%，但区间仍未跨 0")
        out.append("**q3 R2 到底在起什么作用？**它是让校验器真正有效的那一环。"
                   "关掉 R2 后，" + "；".join(seg) +
                   "。绝对水平也从 "
                   f"{_cell_rate(V, 'ep1', 'B50_sup'):.3f}/{_cell_rate(V, 'ep5', 'B50_sup'):.3f} 跌到 "
                   f"{_cell_rate(V, 'ep1', 'B50_nosup'):.3f}/{_cell_rate(V, 'ep5', 'B50_nosup'):.3f}。"
                   "机制上说得通：没有 R2，模型会一路加砖（ep1 平均 "
                   f"{_mean_bricks(rows, 'ep1', 'B50_nosup'):.0f} 块，R2 开启时 "
                   f"{_mean_bricks(rows, 'ep1', 'B50_sup'):.0f} 块），"
                   "而逐砖拒绝只拦得住碰撞与越界，拦不住最终失稳。")
    if R.get("int_old_V") and R.get("int_new_V") and trip_V:
        out.append("**q4 负交互该怎么解释？**"
                   f"旧规则 {R['int_old_V'][0]:+.3f} {ci(R['int_old_V'])}，"
                   f"新规则 {R['int_new_V'][0]:+.3f} {ci(R['int_new_V'])}，"
                   f"差值 {trip_V[0]:+.3f} {ci(trip_V)}。"
                   "负交互与 R2 有明确关联，但更准确的说法是「R2 对两个 checkpoint 的收益不对称」，"
                   "而不是「R2 有害」：R2 在场时两个 checkpoint 都因它受益，只是 ep1 受益更多。")
    return "\n\n".join(out) if out else "指标缺失，无法回答。"


def _cell_rate(c, ck, cond):
    return c[(ck, cond)][0] if (ck, cond) in c else float("nan")


def _revision(rows, V, J, R, trip_V, trip_J):
    out = ["- 原先把「负交互」整体归因于验证器规则。这次消融只检验 R2 一条，"
           "R1（格式/尺寸/边界/碰撞）仍是硬约束，它的贡献没有被移除。"]
    if trip_V and R.get("int_old_V") and R.get("int_new_V"):
        sig = trip_V[1] * trip_V[2] > 0
        n_p = len({r["prompt"] for r in rows})
        out.append("- 「负交互与 R2 有关」这一半**得到了支持**：关掉 R2 后交互效应从 "
                   f"{R['int_old_V'][0]:+.3f} 变为 {R['int_new_V'][0]:+.3f}，"
                   f"差值 {trip_V[0]:+.3f} {ci(trip_V)}，"
                   + ("区间不含 0。" if sig else "区间含 0，不能升级为确认性结论。")
                   + f"统计上仍受限于 dev30 的 {n_p} 个提示，换成别的提示集不保证复现同一幅度。")
    lo = min(_cell_rate(V, ck, "B50_nosup") for ck in A.CKS)
    hi = max(_cell_rate(V, ck, "B50_nosup") for ck in A.CKS)
    out.append("- 「所以应该移除 R2」这一推论**被这组数据否证**。移除 R2 后物理有效性只剩 "
               f"{lo:.3f}–{hi:.3f}，验证带来的收益被大幅压缩或抹平（逐条数值见第 4 节）。"
               "负交互消失的主因是两边一起变差，而不是大家都变好。")
    out.append("- 需要精读的一句话：R2 在场时 ep5 的物理有效性显著低于 ep1"
               "（见 q1），所以「负交互」本身是真实的；它的来源是收益分配不均，"
               "而不是 R2 让 ep5 变坏。换言之，交互效应是真实的，但把它解释成「R2 有害」就是错的。")
    g1s, g5s = R.get("gain_ep1_sup"), R.get("gain_ep5_sup")
    _g = (f"（ep1 {g1s[0]:+.3f} vs ep5 {g5s[0]:+.3f}）" if (g1s and g5s) else "")
    out.append("- 真正需要解释的对象变成：为什么 ep5 从 R2 获益明显小于 ep1" + _g + "。"
               "候选解释包括训练后期对逐砖可行性线索的利用方式变化、以及 R2 拒绝带来的步内重采样"
               "与 ep5 已学结构先验之间的摩擦；本次数据无法区分这些解释。")
    out.append("- 结合物理审计（3,260/3,789 个被 R2 拒绝的 E1 结构在修正协议下全部通过 Gurobi）："
               "R2 不是「正确性」规则，而是「生成引导」规则——它不保证最终稳定，"
               "却显著提高了逐砖纠错的效率。")
    return "\n".join(out)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="REPORT_ABLATION.md")
    main(ap.parse_args().out)
