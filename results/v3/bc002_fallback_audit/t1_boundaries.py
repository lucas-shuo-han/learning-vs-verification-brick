"""BC-002 Task 1: rebuild the checked/fallback boundary for every structure that has a fallback.

Verifies PROTOCOL.md §1 assertions, then records the R1-R4 layer verdicts for Prefix-only and Full.
Writes boundaries.json. No Gurobi here (Task 3 adds R5).
"""
from __future__ import annotations

import json
from collections import Counter

import bc002_lib as L

rows = L.load()
lab = L.label_map()
frozen = L.frozen_gurobi()

asserts = Counter()
out = []
skipped = []
for r in rows:
    if not r["n_free_lines"]:
        continue
    sp = L.split_row(r)
    for k, v in sp["ok"].items():
        asserts[k] += int(v)
    key = f"eval_ruleab_{r['_tag']}|{r['structure_id']}"
    if not sp["all_ok"]:
        skipped.append({"tag": r["_tag"], "idx": r["idx"], "failed": [k for k, v in sp["ok"].items() if not v]})
        continue
    pre, suf = sp["prefix"], sp["suffix"]
    full = pre + suf
    gp = L.layer_verdicts(pre) if pre else None
    gf = L.layer_verdicts(full)
    out.append({
        "key": key,
        "tag": r["_tag"], "ckpt": r["_ckpt"], "cond": r["_cond"], "seed": r["_seed"], "idx": r["idx"],
        "label": lab.get(r["structure_id"], "?"), "structure_id": r["structure_id"],
        "fallback_reason": r["fallback_reason"], "fallback_step": r["fallback_step"],
        "prefix_n": len(pre), "suffix_n": len(suf), "full_n": len(full),
        "rejections_used": r["rejections_used"], "end": r["end"],
        "frozen_failure": frozen.get(key, {}).get("failure"),
        "frozen_ok": frozen.get(key, {}).get("ok"),
        "prefix": gp, "full": gf,
    })

json.dump({"asserts": dict(asserts), "n_structures": len(out), "n_skipped": len(skipped),
           "skipped": skipped, "rows": out},
          open(L.HERE / "boundaries.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print("assert pass counts:", dict(asserts))
print("structures:", len(out), "skipped:", len(skipped))
print("by reason:", Counter(o["fallback_reason"] for o in out))
print("prefix n median:", sorted(o["prefix_n"] for o in out)[len(out) // 2])
print("suffix n total:", sum(o["suffix_n"] for o in out))
for layer in ("r1", "r2", "r3", "r4"):
    for side in ("prefix", "full"):
        n = sum(1 for o in out if o[side] and o[side][f"{layer}_ok"])
        print(f"  {side:6s} {layer}_ok = {n}/{len(out)}")
print("prefix empty:", sum(1 for o in out if o["prefix_n"] == 0))
print("frozen_ok among these:", Counter(o["frozen_ok"] for o in out))
