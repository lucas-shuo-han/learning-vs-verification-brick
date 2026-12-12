# -*- coding: utf-8 -*-
"""S12: spread of height / footprint / brick count inside the three contested categories."""
import json, os, statistics
import pyarrow as pa

ROOT = (__import__("os").environ.get("BRICK_ROOT", __import__("os").getcwd()) + "")
ARROW = os.path.join(ROOT, r"data\hf_cache\AvaLovelace___stable_text2_brick\default\0.0.0"
                           r"\fd4c7b12cf925325665b7d1117615a18f1296b7a\stable_text2_brick-test.arrow")
DIAG = os.path.join(ROOT, r"results\v3\bc003_blind_semantic\diag")
CATS = {"03593526": "jar", "04460130": "tower", "02924116": "bus", "04379243": "table", "02958343": "car"}
acc = {c: {"z": [], "n": [], "w": [], "d": []} for c in CATS}

def parse(bricks):
    xs = ys = zs = None
    xs, ys, zs = [], [], []
    for line in bricks.split("\n"):
        line = line.strip()
        if not line:
            continue
        try:
            dims, pos = line.split(" (")
            h, w = map(int, dims.split("x"))
            x, y, z = map(int, pos.rstrip(")").split(","))
        except Exception:
            continue
        xs += [x, x + h]; ys += [y, y + w]; zs.append(z)
    if not xs:
        return None
    return max(zs), len(zs), max(xs) - min(xs), max(ys) - min(ys)

with pa.memory_map(ARROW, "r") as src:
    for b in pa.ipc.open_stream(src):
        for i, cid in enumerate(b.column("category_id").to_pylist()):
            if cid not in acc:
                continue
            r = parse(b.column("bricks")[i].as_py() or "")
            if not r:
                continue
            z, n, w, d = r
            a = acc[cid]
            a["z"].append(z); a["n"].append(n); a["w"].append(w); a["d"].append(d)

def q(v, p):
    v = sorted(v)
    return v[min(len(v) - 1, int(p * len(v)))]

out = {}
for c, name in CATS.items():
    a = acc[c]
    out[name] = {"n": len(a["z"]),
                 "zmax_p10_med_p90": [q(a["z"], .1), q(a["z"], .5), q(a["z"], .9)],
                 "bricks_p10_med_p90": [q(a["n"], .1), q(a["n"], .5), q(a["n"], .9)],
                 "width_p10_med_p90": [q(a["w"], .1), q(a["w"], .5), q(a["w"], .9)],
                 "depth_p10_med_p90": [q(a["d"], .1), q(a["d"], .5), q(a["d"], .9)]}
    print(f"{name:6s} n={out[name]['n']:4d} zmax p10/50/90={out[name]['zmax_p10_med_p90']} "
          f"bricks={out[name]['bricks_p10_med_p90']} W={out[name]['width_p10_med_p90']} D={out[name]['depth_p10_med_p90']}")

json.dump(out, open(os.path.join(DIAG, "category_spread.json"), "w"), indent=1)
print("wrote category_spread.json")
