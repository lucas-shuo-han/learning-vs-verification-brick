# -*- coding: utf-8 -*-
"""S13: what the missing part actually is -- layer-by-layer, prefix vs full vs dataset reference."""
import json, os, sys

ROOT = (__import__("os").environ.get("BRICK_ROOT", __import__("os").getcwd()) + "")
V3 = os.path.join(ROOT, "results", "v3")
BC3 = os.path.join(V3, "bc003_blind_semantic")
DIAG = os.path.join(BC3, "diag")
sys.path.insert(0, os.path.join(V3, "bc002_fallback_audit"))
import bc002_lib as L  # noqa: E402

BK = json.load(open(os.path.join(BC3, "blind_key.json"), encoding="utf-8"))["pairs"]
REFS = json.load(open(os.path.join(DIAG, "refs.json"), encoding="utf-8"))["pairs"]
SAMP = {json.loads(l)["key"]: json.loads(l) for l in
        open(os.path.join(V3, "bc002b_prefix_semantics", "samples.jsonl"), encoding="utf-8")}

PAIRS = ["P02", "P03", "P06", "P07"]


def profile(lines):
    zs = {}
    cells = {}
    for c in lines:
        hw = L.parse(c)
        if not hw or not L.in_grid(hw):
            continue
        z = hw[4]
        zs[z] = zs.get(z, 0) + 1
        cells.setdefault(z, set()).update((i, j) for (i, j, _) in L.cells_of(hw))
    if not zs:
        return None
    top = max(zs)
    return {"layers": dict(sorted(zs.items())), "zmax": top,
            "top_bricks": zs[top], "top_cells": len(cells[top])}


print(f"{'pair':4} {'side':6} {'n':4} {'zmax':4} {'top_bricks':10} {'top_cells':9}  layer counts (z:count)")
rows = []
for pid in PAIRS:
    b = BK[pid]
    s = SAMP[b["key"]]
    pre = [l for l in s["prefix_text"].split("\n") if l.strip()]
    full = [l for l in s["full_text"].split("\n") if l.strip()]
    ref = [l for l in REFS[b["key"].split("|")[1]]["bricks"].split("\n") if l.strip()]
    for name, lines in (("prefix", pre), ("full", full), ("ref", ref)):
        p = profile(lines)
        print(f"{pid:4} {name:6} {len(lines):4d} {p['zmax']:4d} {p['top_bricks']:10d} {p['top_cells']:9d}  {p['layers']}")
        rows.append({"pair": pid, "side": name, "n": len(lines), **p})
    print()

json.dump(rows, open(os.path.join(DIAG, "layer_profiles.json"), "w"), indent=1)
print("wrote layer_profiles.json")
