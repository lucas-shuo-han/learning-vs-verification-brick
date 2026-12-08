"""Offline decomposition of *why* a final structure fails, for the R1-only (R2 off) arm.

Why not just read `final_failure`
---------------------------------
`brickexp.checker.check()` stops at the first failing gate (format -> bounds -> collision ->
floating -> mechanics), so one label hides co-occurring problems: a structure that is both
disconnected and has a hanging brick is reported as `floating` only.  This script evaluates the
four requested categories **independently** on the same final structure:

  悬空 (floating)      a brick with nothing above *and* nothing below it      BrickStructure.brick_floats
  不连通 (disconnected) some voxel is not connected to the ground             connectivity_scores
  碰撞 (collision)      a brick voxel already occupied by an earlier brick     BrickStructure.brick_collides
  力学不稳 (unstable)   Gurobi says it would collapse                         gurobi_ablation.json

Mechanics are *not* re-solved here: `gurobi_ablation.json` already holds the corrected-protocol
verdict for every structure that reached that gate.  Structures that failed a cheaper gate never
reached Gurobi, and are reported as "not evaluated" rather than silently counted as stable.

  python results/v3/physics_rule_ablation/failure_modes.py
Writes failure_modes.md / failure_modes.json.  Read-only with respect to generated results.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

import analyze_ablation as A  # noqa: E402  (reuse the same parser + label map)

from brickexp.checker import parse  # noqa: E402
from brickgpt.data import BrickStructure  # noqa: E402

COND_CN = {"B0": "B=0", "B50_sup": "B=50 旧 R1+R2", "B50_nosup": "B=50 仅 R1（R2 关闭）"}


def inspect(text: str) -> dict:
    """Independent structural flags for one final structure.  Never short-circuits."""
    out = {"parse_ok": False, "n_bricks": 0, "n_oob": 0, "n_collision": 0, "n_floating": 0,
           "disconnected": None, "n_components_without_ground": None}
    bricks, err, bad = parse(text or "")
    if bricks is None:
        return out
    out["parse_ok"] = True
    out["n_bricks"] = len(bricks)
    s = BrickStructure([], world_dim=20)
    for b in bricks:
        if not (b.x >= 0 and b.y >= 0 and b.x + b.h <= 20 and b.y + b.w <= 20 and 0 <= b.z < 20):
            out["n_oob"] += 1
            continue
        if s.brick_collides(b):
            out["n_collision"] += 1
            continue
        s.add_brick(b)
    out["n_floating"] = sum(1 for b in s.bricks if s.brick_floats(b))
    try:
        sc = s.connectivity_scores()
        bad_vox = [i for i, b in enumerate(s.bricks) if (sc[b.slice] >= 1).any()]
        out["disconnected"] = bool(bad_vox)
        out["n_bricks_not_grounded"] = len(bad_vox)
    except Exception as e:  # noqa: BLE001  connectivity needs networkx; never hide the failure
        out["connectivity_error"] = f"{type(e).__name__}: {e}"[:120]
    return out


def main():
    rows = A.load()
    G = json.loads((HERE / "gurobi_ablation.json").read_text(encoding="utf-8"))
    raw = {}
    for f in sorted((HERE / "runs").glob("eval_ruleab_*.jsonl")):
        for ln in f.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                r = json.loads(ln)
                raw[f"{f.stem}|{r['structure_id']}"] = (r["attempts"][0].get("raw") or "")

    detail = {}
    for r in rows:
        text = raw.get(r["key"], "")
        d = inspect(text)
        g = G.get(r["key"], {})
        d["gurobi"] = g.get("failure", "missing")
        d["gurobi_first_bad"] = g.get("first_bad_index")
        d["key"] = r["key"]
        detail[r["key"]] = d

    def flags(d):
        """Independent, non-exclusive categories (a structure can be in several)."""
        return {
            "format": d["gurobi"] == "format",
            "out_of_bounds": d["n_oob"] > 0,
            "collision": d["n_collision"] > 0,
            "floating": d["n_floating"] > 0,
            "disconnected": bool(d.get("disconnected")),
            "unstable": d["gurobi"] == "unstable",
        }

    by_cell = {}
    for r in rows:
        by_cell.setdefault((r["ckpt"], r["cond"]), []).append(detail[r["key"]])

    md = ["# R1-only 组的物理失败原因分解（离线）", ""]
    md.append("每个最终结构独立评估四个类别，互不排斥。机械稳定性直接取自修正协议的 Gurobi 判决，"
              "不重新求解；未走到 Gurobi 的结构记为「未评估」，而不是当作稳定。")
    md.append("")
    md.append("定义：**悬空** 指某块砖上下都没有任何砖（`brick_floats`）；**不连通** 指存在体素无法"
              "连到地面（`connectivity_scores`）；**碰撞** 指某块砖占用了此前已占的体素；"
              "**力学不稳** 指 Gurobi 判定会坍塌。")
    md.append("")
    md.append("**口径说明**：BrickStructure 不接受重叠砖，所以悬空与不连通是在**剔除越界砖与碰撞砖之后的重建结构**上计算的；")
    md.append("碰撞严重的结构，其不连通计数因此是在一个子结构上得到的，会低估原始输出的连通性失败程度。")
    md.append("")

    for ck in A.CKS:
        for cond in A.CONDS:
            sub = by_cell.get((ck, cond))
            if not sub:
                continue
            n = len(sub)
            cnt = Counter()
            for d in sub:
                for k, v in flags(d).items():
                    if v:
                        cnt[k] += 1
            clean = [d for d in sub if d["parse_ok"] and d["n_oob"] == 0 and d["n_collision"] == 0]
            nc = len(clean)
            md.append(f"## {ck} / {COND_CN[cond]}（n={n}）")
            md.append("")
            md.append("| 类别 | 命中结构数 | 占比 |")
            md.append("|---|---|---|")
            for k, label in (("format", "格式失败（无法解析）"), ("out_of_bounds", "越界砖"),
                             ("collision", "碰撞"), ("floating", "最终悬空"),
                             ("disconnected", "整体不连通"), ("unstable", "力学不稳定（Gurobi）")):
                md.append(f"| {label} | {cnt.get(k, 0)} | {cnt.get(k, 0) / n:.1%} |")
            md.append("")
            md.append(f"**R1 全过的子集**：{nc}/{n} 个结构没有格式、越界、碰撞问题（R1 抓不到它们）。"
                      f"其中最终悬空 {sum(1 for d in clean if d['n_floating']) } 个、"
                      f"整体不连通 {sum(1 for d in clean if d.get('disconnected'))} 个、"
                      f"力学不稳 {sum(1 for d in clean if d['gurobi'] == 'unstable')} 个、"
                      f"完全通过 {sum(1 for d in clean if d['gurobi'] == 'ok')} 个。")
            md.append("")
            tot_b = sum(d["n_bricks"] for d in sub)
            md.append(f"砖块级：共 {tot_b} 块砖，其中越界 {sum(d['n_oob'] for d in sub)} 块、"
                      f"碰撞 {sum(d['n_collision'] for d in sub)} 块、悬空 {sum(d['n_floating'] for d in sub)} 块。")
            md.append("")

    # cross-condition summary for the R1-clean subset
    md.append("## R1-only 与 R1+R2 的对照（R1 全过的子集）")
    md.append("")
    md.append("| checkpoint | 条件 | R1 全过 | 其中悬空 | 其中不连通 | 其中力学不稳 | 其中通过 |")
    md.append("|---|---|---|---|---|---|---|")
    for ck in A.CKS:
        for cond in A.CONDS:
            sub = by_cell.get((ck, cond))
            if not sub:
                continue
            clean = [d for d in sub if d["parse_ok"] and d["n_oob"] == 0 and d["n_collision"] == 0]
            md.append(f"| {ck} | {COND_CN[cond]} | {len(clean)} | "
                      f"{sum(1 for d in clean if d['n_floating'])} | "
                      f"{sum(1 for d in clean if d.get('disconnected'))} | "
                      f"{sum(1 for d in clean if d['gurobi'] == 'unstable')} | "
                      f"{sum(1 for d in clean if d['gurobi'] == 'ok')} |")
    md.append("")
    md.append("读法：R1 全过的结构里，若「不连通」远多于「力学不稳」和「通过」，说明去掉 R2 之后的失败"
              "主要不是模型「搭不稳」，而是模型根本没把结构连成一片——R1 这一类逐砖局部规则在结构层面"
              "没有等效约束，R2 恰好补上了这一空缺。")
    md.append("")

    (HERE / "failure_modes.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (HERE / "failure_modes.json").write_text(json.dumps({
        "cells": {f"{k[0]}|{k[1]}": {
            "n": len(v),
            "flags": dict(Counter(k2 for d in v for k2, on in flags(d).items() if on)),
            "r1_clean": sum(1 for d in v if d["parse_ok"] and d["n_oob"] == 0 and d["n_collision"] == 0),
        } for k, v in by_cell.items()},
        "per_structure": {k: {kk: vv for kk, vv in v.items() if kk != "key"} for k, v in detail.items()},
    }, indent=1, ensure_ascii=False), encoding="utf-8")
    print("wrote", HERE / "failure_modes.md")
    for k, v in by_cell.items():
        print(k, "n=", len(v))


if __name__ == "__main__":
    main()
