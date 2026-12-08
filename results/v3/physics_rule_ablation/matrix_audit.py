"""Audit the frozen 540-output manifest against what actually exists on disk.

Answers, with no guessing:
  * which of the 18 (checkpoint x condition x seed) runs exist, and how many outputs each holds
  * exactly which 300 outputs the current 240 are missing, cell by cell
  * which runs are needed to complete each seed, so the remaining work can be split into
    independently downloadable batches that each leave the design usable

  python results/v3/physics_rule_ablation/matrix_audit.py
Writes MATRIX_AUDIT.md and matrix_audit.json next to this file.  Read-only with respect to results.
"""
from __future__ import annotations

import json
import re
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT_DIR = HERE / "kaggle_output"
CKS = ["ep1", "ep5"]
CONDS = ["B0", "B50_sup", "B50_nosup"]
SEEDS = [0, 1, 2]
N_PROMPTS = 30
TAG = re.compile(r"^eval_ruleab_(ep\d+)_(B\d+(?:_sup|_nosup)?)_s(\d+)$")


def scan():
    """filename stem -> (row count, holding directory) for every downloaded run file."""
    found = {}
    for d in sorted(p for p in OUT_DIR.iterdir() if p.is_dir()):
        for f in sorted(d.glob("eval_ruleab_*.jsonl")):
            n = sum(1 for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip())
            prev = found.get(f.stem)
            if prev and prev[0] != n:
                raise SystemExit(f"conflicting copies of {f.stem}: {prev} vs {(n, d.name)}")
            found[f.stem] = (n, d.name)
    return found


def main():
    found = scan()
    cells = {}
    for s in found:
        m = TAG.match(s)
        if not m:
            raise SystemExit(f"unexpected run file: {s}")
        cells.setdefault((m.group(1), m.group(2), int(m.group(3))), []).append(s)

    have_runs = {k for k, v in cells.items() if sum(found[s][0] for s in v) == N_PROMPTS}
    rows = []

    def cell_status(ck, cond, sd):
        n = sum(found[s][0] for s in cells.get((ck, cond, sd), []))
        return n

    total = sum(cell_status(*k) for k in product(CKS, CONDS, SEEDS))
    missing_runs = [k for k in product(CKS, CONDS, SEEDS) if cell_status(*k) < N_PROMPTS]
    missing_outputs = N_PROMPTS * len(missing_runs) - sum(cell_status(*k) for k in missing_runs)

    md = ["# 540 输出 manifest 核对", ""]
    md.append("对照表：预注册矩阵为 2 checkpoint × 3 条件 × 3 seed × 30 提示 = 540 个输出。")
    md.append("")
    md.append(f"- 已生成并在本地的输出：**{total}** 个")
    md.append(f"- 缺失输出：**{missing_outputs}** 个，分布在 {len(missing_runs)} 个 run 上")
    md.append(f"- 已完成的 run：**{len(have_runs)}/18**")
    md.append("")
    md.append("## 逐 run 状态")
    md.append("")
    md.append("| checkpoint | 条件 | seed | 输出数 | 状态 | 所在目录 |")
    md.append("|---|---|---|---|---|---|")
    for ck, cond, sd in product(CKS, CONDS, SEEDS):
        n = cell_status(ck, cond, sd)
        d = found.get(f"eval_ruleab_{ck}_{cond}_s{sd}", (0, "-"))[1]
        state = "完整" if n == N_PROMPTS else ("缺失" if n == 0 else "不完整")
        md.append(f"| {ck} | {cond} | {sd} | {n}/{N_PROMPTS} | {state} | {d} |")
    md.append("")
    md.append("## 缺失的 300 个输出（逐 run）")
    md.append("")
    md.append("| run | 缺失输出数 | 该 seed 是否只差这一个 |")
    md.append("|---|---|---|")
    for ck, cond, sd in missing_runs:
        n = cell_status(ck, cond, sd)
        sib = [c for c in product(CKS, CONDS, [sd]) if cell_status(*c) < N_PROMPTS]
        md.append(f"| `{ck}/{cond}/s{sd}` | {N_PROMPTS - n} | {'否' if len(sib) > 1 else '是'} |")
    md.append("")

    # batch plan: finish one seed at a time so every batch leaves a complete design
    md.append("## 批次划分（每批结束后矩阵都可分析）")
    md.append("")
    batches = {}
    for sd in SEEDS:
        need = [f"{ck}/{cond}/s{sd}" for ck, cond, sd2 in product(CKS, CONDS, [sd])
                if sd2 == sd and cell_status(ck, cond, sd) < N_PROMPTS]
        if need:
            batches[f"s{sd}"] = need
    for name, need in batches.items():
        md.append(f"- **{name}**：{len(need)} 个 run，{len(need) * N_PROMPTS} 个输出 —— "
                  + "、".join(f"`{x}`" for x in need))
    md.append("")
    md.append("按 seed 分批而不是按条件分批，是为了让每批结束后都有整数个**完整的** 2×3 设计："
              "补完 s1 后可用 seed 0+1，补完 s2 后可用全部 3 个 seed。任何一批超时或失败，"
              "已经完整的那部分仍然可做平衡分析。")
    md.append("")

    (HERE / "MATRIX_AUDIT.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (HERE / "matrix_audit.json").write_text(json.dumps({
        "total_outputs": total,
        "expected_outputs": 540,
        "missing_outputs": missing_outputs,
        "runs_complete": len(have_runs),
        "runs_expected": len(list(product(CKS, CONDS, SEEDS))),
        "present": {f"{k[0]}|{k[1]}|s{k[2]}": cell_status(*k) for k in product(CKS, CONDS, SEEDS)},
        "batches": batches,
    }, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"generated={total}/540  missing={missing_outputs}  runs={len(have_runs)}/18")
    print("batches:", json.dumps(batches, ensure_ascii=False))
    print("wrote", HERE / "MATRIX_AUDIT.md")


if __name__ == "__main__":
    main()
