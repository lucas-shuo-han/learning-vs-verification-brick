# -*- coding: utf-8 -*-
"""S3: extract dataset reference structures for the 20 evaluated prompts (+ same-category exemplars).

Read-only. Local arrow cache only, no download.
"""
import json, os, collections
import pyarrow as pa

ROOT = (__import__("os").environ.get("BRICK_ROOT", __import__("os").getcwd()) + "")
ARROW = os.path.join(ROOT, r"data\hf_cache\AvaLovelace___stable_text2_brick\default\0.0.0"
                           r"\fd4c7b12cf925325665b7d1117615a18f1296b7a\stable_text2_brick-test.arrow")
DIAG = os.path.join(ROOT, r"results\v3\bc003_blind_semantic\diag")
BK = json.load(open(os.path.join(ROOT, r"results\v3\bc003_blind_semantic\blind_key.json"), encoding="utf-8"))["pairs"]

want = {v["key"].split("|")[1]: pid for pid, v in BK.items()}
print("want", len(want))

def stream():
    with pa.memory_map(ARROW, "r") as src:
        r = pa.ipc.open_stream(src)
        for b in r:
            yield b

# ---- pass 1: locate the 20 reference rows
found = {}
n_rows = 0
for b in stream():
    n_rows += b.num_rows
    ids = b.column("structure_id").to_pylist()
    for i, sid in enumerate(ids):
        if sid in want and sid not in found:
            found[sid] = {
                "structure_id": sid,
                "category_id": b.column("category_id")[i].as_py(),
                "captions": b.column("captions")[i].as_py(),
                "bricks": b.column("bricks")[i].as_py(),
            }
print("scanned rows", n_rows, "found", len(found), "of", len(want))
missing = [want[s] for s in want if s not in found]
print("missing:", missing)
cats = collections.Counter(v["category_id"] for v in found.values())
print("categories of found:", dict(cats))

# ---- pass 2: same-category exemplars (up to 12 per category, deterministic order)
target_cats = set(cats)
ex = collections.defaultdict(list)
for b in stream():
    cid = b.column("category_id").to_pylist()
    for i, c in enumerate(cid):
        if c in target_cats and len(ex[c]) < 12:
            sid = b.column("structure_id")[i].as_py()
            if sid in want:
                continue
            ex[c].append({
                "structure_id": sid,
                "captions": b.column("captions")[i].as_py(),
                "bricks": b.column("bricks")[i].as_py(),
            })
    if all(len(ex[c]) >= 12 for c in target_cats):
        break

for c in target_cats:
    print("exemplars", c, len(ex[c]))

out = {"pairs": {s: found[s] for s in found}, "exemplars": {c: ex[c] for c in ex}}
p = os.path.join(DIAG, "refs.json")
json.dump(out, open(p, "w", encoding="utf-8"), ensure_ascii=False)
print("wrote", p, os.path.getsize(p))
