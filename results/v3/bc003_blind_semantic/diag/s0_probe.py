# -*- coding: utf-8 -*-
"""S0: probe what offline evidence actually exists. Read-only."""
import json, os, sys, collections

V3 = (__import__("os").environ.get("BRICK_ROOT", __import__("os").getcwd()) + "/results/v3")
P = os.path.join(V3, "bc002b_prefix_semantics", "samples.jsonl")

rows = []
with open(P, encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if line:
            rows.append(json.loads(line))

print("n_records:", len(rows))
print("fields:", len(rows[0]))
for k, v in rows[0].items():
    t = type(v).__name__
    if isinstance(v, str):
        print(f"  {k:24s} str  len={len(v):7d}  head={v[:60]!r}")
    elif isinstance(v, list):
        print(f"  {k:24s} list len={len(v):4d}  head={v[:3]}")
    elif isinstance(v, dict):
        print(f"  {k:24s} dict keys={list(v)[:10]}")
    else:
        print(f"  {k:24s} {t}  {v!r}")

# field presence histogram
print("\nfield presence:")
for k in rows[0]:
    c = sum(1 for r in rows if k in r)
    print(f"  {k:24s} {c}/{len(rows)}")
