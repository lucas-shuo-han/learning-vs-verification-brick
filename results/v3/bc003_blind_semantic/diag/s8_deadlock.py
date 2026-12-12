# -*- coding: utf-8 -*-
"""S8: population-level deadlock statistics over all 175 non-empty-prefix structures.

Answers three offline-decidable questions:
  D1  is the stopping step deterministic?  (distinct candidates / tries at the terminal step)
  D2  was a legal continuation available one z-level away?  (same H,W,x,y, z +/- 1)
  D3  how large is the truncated prefix relative to the dataset reference?
"""
from __future__ import annotations
import json, os, sys, collections, statistics

ROOT = (__import__("os").environ.get("BRICK_ROOT", __import__("os").getcwd()) + "")
V3 = os.path.join(ROOT, "results", "v3")
DIAG = os.path.join(V3, "bc003_blind_semantic", "diag")
sys.path.insert(0, os.path.join(V3, "bc002_fallback_audit"))
import bc002_lib as L  # noqa: E402

BK = json.load(open(os.path.join(V3, "bc003_blind_semantic", "blind_key.json"), encoding="utf-8"))["pairs"]
REFS = json.load(open(os.path.join(DIAG, "refs.json"), encoding="utf-8"))["pairs"]
rows = L.load()

def occ_of(lines):
    occ = set()
    for c in lines:
        hw = L.parse(c)
        if hw and L.in_grid(hw):
            occ |= L.cells_of(hw)
    return occ

def legal(cand, occ):
    hw = L.parse(cand)
    if hw is None or (hw[0], hw[1]) not in L.DIMS or not L.in_grid(hw):
        return False
    cells = L.cells_of(hw)
    if cells & occ:
        return False
    h, w, x, y, z = hw
    if z > 0 and not any((i, j, z - 1) in occ for (i, j) in L.footprint(hw)):
        return False
    return True

stat = []
for r in rows:
    sp = L.split_row(r)
    if not sp["all_ok"]:
        continue
    prefix = sp["prefix"]
    if not prefix:
        continue
    n = len(prefix)
    term = [e for e in r["log"] if e.get("step") == n and e["res"] not in ("ok", "eos")]
    occ = occ_of(prefix)
    cands = [e["cand"] for e in term]
    distinct = len(set(cands))
    # one-level shift availability among the distinct candidates
    shift_ok = 0
    for c in set(cands):
        hw = L.parse(c)
        if not hw:
            continue
        h, w, x, y, z = hw
        if legal("%dx%d (%d,%d,%d)" % (h, w, x, y, z + 1), occ) or legal("%dx%d (%d,%d,%d)" % (h, w, x, y, z - 1), occ):
            shift_ok += 1
    ref = REFS.get(r["structure_id"])
    ref_n = len([l for l in ref["bricks"].split("\n") if l.strip() and L.parse(l)]) if ref else None
    stat.append({
        "key": r["_tag"] + "|" + r["structure_id"], "idx": r["idx"], "label": r["caption"][:40],
        "stop": r["fallback_reason"], "n_prefix": n, "n_term": len(term), "n_distinct": distinct,
        "n_shift_ok": shift_ok, "term_reasons": dict(collections.Counter(e["res"] for e in term)),
        "ref_n": ref_n,
    })

print("n structures (non-empty prefix):", len(stat))
print("stop:", dict(collections.Counter(s["stop"] for s in stat)))
det = [s for s in stat if s["n_term"] and s["n_distinct"] <= 3]
print(f"terminal step with <=3 distinct candidates: {len(det)}/{len(stat)}")
print(f"terminal step with exactly 1 distinct candidate: {sum(1 for s in stat if s['n_distinct']==1)}")
ratios = [s["n_distinct"] / s["n_term"] for s in stat if s["n_term"]]
print(f"distinct/tries median: {statistics.median(ratios):.2f}")
shift = [s for s in stat if s["n_distinct"]]
has_shift = [s for s in shift if s["n_shift_ok"] > 0]
print(f"structures where >=1 terminal candidate had a legal z-shift: {len(has_shift)}/{len(shift)}")
print("terminal reason mix:", dict(collections.Counter(
    max(s["term_reasons"], key=s["term_reasons"].get) for s in stat if s["term_reasons"])))
withref = [s for s in stat if s["ref_n"]]
fr = [s["n_prefix"] / s["ref_n"] for s in withref]
print(f"prefix / reference bricks (n={len(withref)}): median {statistics.median(fr):.2f}, "
      f"p10 {sorted(fr)[len(fr)//10]:.2f}, p90 {sorted(fr)[9*len(fr)//10]:.2f}")

json.dump(stat, open(os.path.join(DIAG, "deadlock_stats.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("wrote deadlock_stats.json")
