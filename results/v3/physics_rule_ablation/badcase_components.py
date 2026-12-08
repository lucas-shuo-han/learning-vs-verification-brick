"""Voxel-component count for every final structure (offline, read-only).

Why this is here
----------------
The frozen validity metric V is: no brick floats, every brick is in a stack that reaches the
ground, and Gurobi finds the structure in equilibrium.  "Connected" in
`brickgpt.stability_analysis.connectivity_analysis` only joins bricks that sit in *adjacent
layers* with footprint overlap (a brick at z=0 is joined to the ground); bricks that merely touch
side by side in the same layer are NOT joined.  So V does not certify "one connected object", and
the bad-case renders show structures that are visibly several separate pieces while V=1.

This script measures that directly: 6-connected components of the occupied voxels, and how many of
them touch z=0.  It changes nothing about V; it only says what V was certifying.

  python results/v3/physics_rule_ablation/badcase_components.py
Writes badcase_components.json.
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))

from brickexp.checker import parse  # noqa: E402
from brickgpt.data import BrickStructure  # noqa: E402

G = 20


def components(text: str) -> dict:
    out = {"parse_ok": False, "components": None, "grounded": None, "largest_share": None}
    bricks, err, _ = parse(text or "")
    if bricks is None:
        return out
    s = BrickStructure([], world_dim=G)
    for b in bricks:
        if not (b.x >= 0 and b.y >= 0 and b.x + b.h <= G and b.y + b.w <= G and 0 <= b.z < G):
            continue
        if s.brick_collides(b):
            continue
        s.add_brick(b)
    occ = np.asarray(s.voxel_occupancy) > 0
    out["parse_ok"] = True
    if not occ.any():
        out.update(components=0, grounded=0, largest_share=0.0)
        return out
    lab = np.zeros(occ.shape, dtype=np.int32)
    cur = 0
    idx = np.argwhere(occ)
    for start in idx:
        if lab[tuple(start)]:
            continue
        cur += 1
        stack = [tuple(start)]
        lab[tuple(start)] = cur
        while stack:
            x, y, z = stack.pop()
            for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                a, b_, c = x + dx, y + dy, z + dz
                if 0 <= a < G and 0 <= b_ < G and 0 <= c < G and occ[a, b_, c] and not lab[a, b_, c]:
                    lab[a, b_, c] = cur
                    stack.append((a, b_, c))
    sizes = np.bincount(lab.ravel())[1:]
    grounded = sum(1 for k in range(1, cur + 1) if (lab[:, :, 0] == k).any())
    out.update(components=int(cur), grounded=int(grounded),
               largest_share=float(sizes.max() / sizes.sum()))
    return out


def main():
    rows = list(csv.DictReader(open(HERE / "per_sample.tsv", encoding="utf-8"), delimiter="\t"))
    raw = {}
    for f in sorted((HERE / "runs").glob("eval_ruleab_*.jsonl")):
        for ln in f.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                r = json.loads(ln)
                raw[f"{f.stem}|{r['structure_id']}"] = r["attempts"][0].get("raw") or ""

    detail, cells = {}, {}
    for r in rows:
        d = components(raw.get(r["key"], ""))
        d["V"] = int(r["V"])
        detail[r["key"]] = d
        cells.setdefault(f"{r['ckpt']}|{r['cond']}", Counter())[
            f"components={d['components']}" if d["components"] else "none"] += 1

    valid = [d for d in detail.values() if d["V"] == 1 and d["components"]]
    multi = [d for d in valid if d["components"] > 1]
    print(f"V=1 structures: {len(valid)}; with >=2 components: {len(multi)} "
          f"({len(multi) / len(valid):.1%}); max components {max(d['components'] for d in valid)}")
    print("component-count histogram (V=1):", dict(sorted(Counter(d["components"] for d in valid).items())))
    allv = [d for d in detail.values() if d["components"]]
    multi_all = [d for d in allv if d["components"] > 1]
    print(f"all 540: >=2 components {len(multi_all)}/{len(allv)}")
    print("by cell (>=2 components / n):")
    for k in sorted(cells):
        sub = [detail[r["key"]] for r in rows if f"{r['ckpt']}|{r['cond']}" == k]
        n2 = sum(1 for d in sub if (d["components"] or 0) > 1)
        nv = sum(1 for d in sub if d["V"] == 1)
        print(f"  {k:18s} {n2:3d}/{len(sub):3d}   of the {nv} valid: "
              f"{sum(1 for d in sub if d['V'] == 1 and (d['components'] or 0) > 1)}")

    (HERE / "badcase_components.json").write_text(json.dumps({
        "per_key": detail,
        "cells": {k: dict(v) for k, v in cells.items()},
        "summary": {"v1": len(valid), "v1_multi": len(multi)},
    }, indent=1, ensure_ascii=False), encoding="utf-8")
    print("wrote", HERE / "badcase_components.json")


if __name__ == "__main__":
    main()
