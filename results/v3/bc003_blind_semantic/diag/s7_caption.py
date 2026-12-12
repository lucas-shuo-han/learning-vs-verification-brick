# -*- coding: utf-8 -*-
"""S7: caption-side evidence (H2). Lexical inventory + per-structure caption multiplicity."""
import json, os, re, collections, statistics

ROOT = (__import__("os").environ.get("BRICK_ROOT", __import__("os").getcwd()) + "")
DIAG = os.path.join(ROOT, r"results\v3\bc003_blind_semantic\diag")
REFS = json.load(open(os.path.join(DIAG, "refs.json"), encoding="utf-8"))
DS = json.load(open(os.path.join(DIAG, "dataset_stats.json"), encoding="utf-8"))
BK = json.load(open(os.path.join(ROOT, r"results\v3\bc003_blind_semantic\blind_key.json"), encoding="utf-8"))["pairs"]
VAL30 = [json.loads(l) for l in open(os.path.join(ROOT, r"data\splits\p4_val30.jsonl"), encoding="utf-8")]

# ---- 1. the 5 captions the dataset ships for each evaluated reference
print("### per-structure caption set (the prompt is 1 of 5)")
for pid in ["P01", "P02", "P04", "P05", "P07", "P09"]:
    b = BK[pid]
    sid = b["key"].split("|")[1]
    ref = REFS["pairs"].get(sid)
    if not ref:
        continue
    caps = ref["captions"]
    print(f"\n{pid}  asked: {b['prompt']!r}   caption in set: {b['prompt'] in caps}")
    for c in caps:
        print("    -", c)

# ---- 2. lexical inventory: which adjective families carry the prompt
FAM = {
    "unique": r"\bunique\b", "intricate": r"\bintricate\b", "minimal": r"\bminimal\b",
    "compact": r"\bcompact\b", "geometric": r"\bgeometric\b", "angular": r"\bangular\b",
    "stepped": r"\bstepped\b", "segmented": r"\bsegmented\b", "blocky": r"\bblocky\b",
    "elegant": r"\belegant\b", "interesting": r"\binteresting\b", "complex": r"\bcomplex\b",
    "simple": r"\bsimple\b", "perfect": r"\bperfect\b",
}
vals = [r["caption"] for r in VAL30]
print(f"\n### adjective families in the 30 evaluation prompts (n={len(vals)})")
for fam, pat in FAM.items():
    hit = [v for v in vals if re.search(pat, v, re.I)]
    print(f"  {fam:12s} {len(hit):2d}/30  {hit[:3]}")

# ---- 3. how many of the 30 eval prompts name only shape adjectives, no functional part
PARTS = r"\b(leg|legs|backrest|armrest|seat|shelf|shelves|handle|wheel|wheels|door|roof|drawer|compartment|top|base|side|sides|profile|cushion|lid|spout)\b"
n_part = sum(1 for v in vals if re.search(PARTS, v, re.I))
print(f"\n  prompts naming at least one physical part/feature: {n_part}/30")
print(f"  prompts naming only 'profile/shape' words:        {30 - n_part}/30")

# ---- 4. structural spread inside the 3 categories named by the order
print("\n### intra-category structural spread (test split)")
for cid in ["03593526", "04460130", "02924116"]:
    d = DS[cid]
    print(f"  {d['name']:8s} n={d['n_struct']:4d} bricks min/med/max={d['n_bricks']['min']}/{d['n_bricks']['median']:.0f}/{d['n_bricks']['max']} "
          f"zmax_med={d['zmax_median']} footprint_med={d['footprint_median']}")
