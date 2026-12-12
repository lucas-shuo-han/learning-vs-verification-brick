"""BC-002B Task 1: freeze the 175-sample dataset (prefix / full / physics verdicts)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import csv

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BC2 = ROOT / "results" / "v3" / "bc002_fallback_audit"
sys.path.insert(0, str(BC2))

import bc002_lib as L  # noqa: E402  (read-only use of the BC-002 helpers)

rows = L.load()
lab = L.label_map()
B = json.load(open(BC2 / "boundaries.json", encoding="utf-8"))
pre_g = json.load(open(BC2 / "prefix_gurobi.json", encoding="utf-8"))
stop_g = json.load(open(BC2 / "stop_gurobi.json", encoding="utf-8"))
frozen = L.frozen_gurobi()

by = {(r["_tag"], r["idx"]): r for r in rows}
out, excluded = [], []
for o in B["rows"]:
    if o["prefix_n"] == 0:
        excluded.append({"key": o["key"], "reason": "empty prefix (B=0 arm)"})
        continue
    r = by[(o["tag"], o["idx"])]
    sp = L.split_row(r)
    assert sp["all_ok"], o["key"]
    skey = f"eval_ruleab_{o['tag']}|{r['structure_id']}"
    out.append({
        "key": o["key"], "tag": o["tag"], "ckpt": o["ckpt"], "cond": o["cond"], "seed": o["seed"],
        "idx": o["idx"], "label": lab[r["structure_id"]], "caption": r["caption"],
        "prompt_id": r["structure_id"], "structure_key": skey,
        "prefix_n": len(sp["prefix"]), "suffix_n": len(sp["suffix"]),
        "prefix_text": "\n".join(sp["prefix"]),
        "full_text": "\n".join(sp["prefix"] + sp["suffix"]),
        "A_fail": pre_g[o["key"]]["failure"], "A_ok": bool(pre_g[o["key"]]["ok"]),
        "B_fail": frozen[skey]["failure"], "B_ok": bool(frozen[skey]["ok"]),
        "S_fail": stop_g[o["key"]]["failure"], "S_ok": bool(stop_g[o["key"]]["ok"]),
    })

with open(HERE / "samples.jsonl", "w", encoding="utf-8") as f:
    for d in out:
        f.write(json.dumps(d, ensure_ascii=False) + "\n")

print("samples", len(out), "excluded(empty prefix)", len(excluded))
print("A_ok", sum(d["A_ok"] for d in out), "B_ok", sum(d["B_ok"] for d in out), "S_ok", sum(d["S_ok"] for d in out))
from collections import Counter
print("prompts", len({d["prompt_id"] for d in out}), "labels", len({d["label"] for d in out}))
print("label counts", dict(Counter(d["label"] for d in out).most_common(6)))
json.dump({"n": len(out), "n_excluded": len(excluded)}, open(HERE / "samples_meta.json", "w"))
