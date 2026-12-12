# -*- coding: utf-8 -*-
"""S1b: run-log schema, using structure_key match with fallbacks."""
import json, os

RUNS = (__import__("os").environ.get("BRICK_ROOT", __import__("os").getcwd()) + "/results/v3/physics_rule_ablation/runs")
tag, pid = ("eval_ruleab_ep5_B50_sup_s1", "c207f87d-f81b-432e-9bbc-1eeda7addfae")
path = os.path.join(RUNS, tag + ".jsonl")

recs = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
print("n recs:", len(recs))
r0 = recs[0]
print("top keys:", list(r0))
for k, v in r0.items():
    if isinstance(v, str):
        print(f"  {k:18s} str len={len(v)} {v[:90]!r}")
    elif isinstance(v, list):
        print(f"  {k:18s} list n={len(v)} head={json.dumps(v[:2], ensure_ascii=False)[:500]}")
    elif isinstance(v, dict):
        print(f"  {k:18s} dict keys={list(v)[:14]}")
    else:
        print(f"  {k:18s} {type(v).__name__} {v!r}")

print("\nmatch by pid:", [i for i, r in enumerate(recs) if pid in json.dumps(r)][:5])
