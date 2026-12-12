"""BC-001 addendum: what the unchecked fallback appended.

The engine's budget/step-cap fallback appends free-generation lines to the structure WITHOUT
calling local_check (brickexp/brick_reject.py L111-121). This replays every appended line
through the same check against the structure-as-built, so the cost of the escape hatch is
measured instead of assumed.
Convention: cells of a rejected line are still added to occ, because the line IS part of the
final structure that gets rendered and scored.
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict

import bc001_lib as L

rows = L.load()
out = {}
per_tag = defaultdict(lambda: Counter())

for r in rows:
    sup = "nosup" not in r["_cond"]
    raw = [l for l in r["attempts"][0]["raw"].split("\n") if l.strip()]
    acc = [e["cand"] for e in r["log"] if e["res"] == "ok"]
    t = per_tag[r["_tag"]]
    t["rows"] += 1
    if raw[:len(acc)] != acc:
        t["prefix_mismatch"] += 1
        continue
    free = raw[len(acc):]
    if len(free) != r["n_free_lines"]:
        t["free_count_mismatch"] += 1
    t["free_lines"] += len(free)
    occ = set()
    for c in acc:
        hw = L.parse(c)
        if hw:
            occ |= L.cells_of(hw)
    for line in free:
        hw = L.parse(line)
        if hw is None:
            t["free_unparseable"] += 1
            continue
        err = L.local_check(line, occ, sup)[0] or "ok"
        t[f"free_{err}"] += 1
        occ |= L.cells_of(hw)

out["per_tag"] = {k: dict(v) for k, v in sorted(per_tag.items())}

sup_tags = [t for t in per_tag if "sup" in t and "nosup" not in t]
agg = Counter()
for t in sup_tags:
    agg.update(per_tag[t])
out["R2_on_arms_aggregate"] = dict(agg)
tot = agg["free_lines"]
out["R2_on_arms_aggregate"]["pct_would_be_unsupported"] = round(100 * agg["free_unsupported"] / tot, 2) if tot else None
out["R2_on_arms_aggregate"]["pct_would_be_collision"] = round(100 * agg["free_collision"] / tot, 2) if tot else None
out["R2_on_arms_aggregate"]["pct_would_pass"] = round(100 * agg["free_ok"] / tot, 2) if tot else None

nosup_agg = Counter()
for t in per_tag:
    if "nosup" in t:
        nosup_agg.update(per_tag[t])
out["R2_off_arms_aggregate"] = dict(nosup_agg)

json.dump(out, open(L.OUT / "fallback_check.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(out["R2_on_arms_aggregate"], ensure_ascii=False, indent=1))
print("nosup", json.dumps(out["R2_off_arms_aggregate"], ensure_ascii=False))
