"""BC-002 Task 4 addendum: three comparators the main tables do not carry.

1. runaway vertical growth (z >= 20) inside the fallback;
2. groundedness-at-insert for PREFIX bricks, so the suffix rate has a same-rule baseline;
3. whether the first fallback brick is the very placement the checker kept rejecting.
"""
from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict

import bc002_lib as L

rows = L.load()
B = json.load(open(L.HERE / "boundaries.json", encoding="utf-8"))
BR = list(csv.DictReader(open(L.HERE / "fallback_bricks.tsv", encoding="utf-8"), delimiter="\t"))
main_keys = {(o["tag"], o["idx"]) for o in B["rows"] if o["prefix_n"] > 0}
all_keys = {(o["tag"], o["idx"]) for o in B["rows"]}

out = {}

# ---------------- 1. vertical runaway
run = defaultdict(Counter)
for x in BR:
    te = (x["tag"], int(x["idx"]))
    if x["z"] == "":
        continue
    if int(x["z"]) >= 20:
        run[te]["z20"] += 1
    run[te]["n"] += 1
for grp, keys in (("main", main_keys), ("B0", all_keys - main_keys)):
    sel = [te for te in keys if te in run]
    aff = [te for te in sel if run[te]["z20"] > 0]
    out[f"runaway_{grp}"] = {
        "n_structures": len(sel),
        "n_structures_with_z20": len(aff),
        "pct_structures_with_z20": round(100 * len(aff) / len(sel), 2) if sel else None,
        "n_z20_bricks": sum(run[te]["z20"] for te in sel),
        "n_suffix_bricks": sum(run[te]["n"] for te in sel),
        "z20_share_pct": round(100 * sum(run[te]["z20"] for te in sel) / max(1, sum(run[te]["n"] for te in sel)), 2),
        "max_z20_in_one_structure": max((run[te]["z20"] for te in sel), default=0),
    }

# ---------------- 2. prefix groundedness-at-insert (same rule)
def grounded_rate(bricks):
    hws = [L.parse(c) for c in bricks]
    d = L.DSU(max(1, len(hws)))
    fps = [L.footprint(b) if b else set() for b in hws]
    g = []
    for i, b in enumerate(hws):
        if b is None:
            g.append(False)
            continue
        if b[4] == 0:
            d.g[i] = True
        for j in range(i):
            if hws[j] is None or abs(b[4] - hws[j][4]) != 1:
                continue
            if fps[i] & fps[j]:
                d.union(i, j)
        d.g[d.find(i)] = d.g[d.find(i)] or (b[4] == 0)
        g.append(d.grounded(i))
    return g


pre_g = suf_g = 0
pre_n = suf_n = 0
for r in rows:
    if (r["_tag"], r["idx"]) not in main_keys:
        continue
    sp = L.split_row(r)
    if not sp["all_ok"]:
        continue
    g = grounded_rate(sp["prefix"])
    pre_g += sum(g)
    pre_n += len(g)
    suf_g += sum(1 for x in BR if x["tag"] == r["_tag"] and int(x["idx"]) == r["idx"] and x["grounded_at_insert"] == "1")
    suf_n += len(sp["suffix"])
out["grounded_at_insert"] = {"scope": "the 175 structures with a non-empty prefix",
                             "prefix_bricks": pre_n, "prefix_grounded_pct": round(100 * pre_g / max(1, pre_n), 2),
                             "suffix_bricks": suf_n, "suffix_grounded_pct": round(100 * suf_g / max(1, suf_n), 2)}

# ---------------- 3. is the first fallback brick the rejected placement?
c = Counter()
per_reason = defaultdict(Counter)
for r in rows:
    if r["fallback_reason"] not in ("step_cap", "budget_exhausted"):
        continue
    sp = L.split_row(r)
    if not sp["all_ok"] or not sp["suffix"]:
        continue
    last = [e["cand"] for e in r["log"] if e["res"] != "ok" and e["step"] == r["fallback_step"]]
    first = sp["suffix"][0]
    fa = L.parse(first)
    if fa is None:
        k = "unparseable"
    elif first in last:
        k = "identical_string"
    elif any(L.parse(x) and L.parse(x)[2:5] == fa[2:5] for x in last):
        k = "same_xyz_diff_size"
    elif any(L.parse(x) and L.parse(x)[2:4] == fa[2:4] for x in last):
        k = "same_xy_diff_z"
    else:
        k = "different_region"
    c[k] += 1
    per_reason[r["fallback_reason"]][k] += 1
out["first_suffix_vs_last_rejects"] = {
    "n": sum(c.values()), "counts": dict(c.most_common()),
    "pct": {k: round(100 * v / sum(c.values()), 2) for k, v in c.most_common()},
    "by_reason": {k: dict(v.most_common()) for k, v in per_reason.items()},
}

json.dump(out, open(L.HERE / "addendum.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))
