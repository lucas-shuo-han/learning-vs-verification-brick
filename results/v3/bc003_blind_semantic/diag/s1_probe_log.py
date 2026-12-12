# -*- coding: utf-8 -*-
"""S1: probe run-log schema for one known key (P02)."""
import json, os

RUNS = (__import__("os").environ.get("BRICK_ROOT", __import__("os").getcwd()) + "/results/v3/physics_rule_ablation/runs")
key = "eval_ruleab_ep5_B50_sup_s1|c207f87d-f81b-432e-9bbc-1eeda7addfae"
tag, pid = key.split("|")
path = os.path.join(RUNS, tag + ".jsonl")
print("file:", path, os.path.getsize(path))

rec = None
with open(path, encoding="utf-8") as f:
    for line in f:
        o = json.loads(line)
        if o.get("prompt_id") == pid or o.get("key") == key:
            rec = o
            break
print("found:", rec is not None)
print("top-level keys:", list(rec))
for k, v in rec.items():
    if isinstance(v, (str,)):
        print(f"  {k:20s} str len={len(v)} {v[:100]!r}")
    elif isinstance(v, list):
        print(f"  {k:20s} list n={len(v)} head={json.dumps(v[:2], ensure_ascii=False)[:400]}")
    elif isinstance(v, dict):
        print(f"  {k:20s} dict keys={list(v)[:12]}")
    else:
        print(f"  {k:20s} {type(v).__name__} {v!r}")
