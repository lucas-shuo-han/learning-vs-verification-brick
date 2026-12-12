# -*- coding: utf-8 -*-
"""S6: dataset-level statistics for the evaluated categories.

Facts only: per-category structure counts, caption inventory, brick-count and bbox spread.
Streaming pass over the local arrow cache; nothing downloaded.
"""
import json, os, collections, statistics
import pyarrow as pa

ROOT = (__import__("os").environ.get("BRICK_ROOT", __import__("os").getcwd()) + "")
ARROW = os.path.join(ROOT, r"data\hf_cache\AvaLovelace___stable_text2_brick\default\0.0.0"
                           r"\fd4c7b12cf925325665b7d1117615a18f1296b7a\stable_text2_brick-test.arrow")
DIAG = os.path.join(ROOT, r"results\v3\bc003_blind_semantic\diag")

# the 3 categories the order names + the 6 seen in the reviewed pairs
CATS = {
    "02801938": "basket", "02871439": "bookshelf", "02924116": "bus", "02958343": "car",
    "03001627": "chair", "03593526": "jar", "04256520": "sofa", "04379243": "table",
    "04460130": "tower",
}
stat = {c: {"name": n, "n_struct": 0, "caps_per_struct": [], "n_caps_distinct": collections.Counter(),
            "n_bricks": [], "bbox": [], "zmax": []} for c, n in CATS.items()}

def bbox_of(bricks):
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
        return None, None, 0
    return [min(xs), min(ys), max(xs), max(ys)], max(zs), len(zs)

with pa.memory_map(ARROW, "r") as src:
    rd = pa.ipc.open_stream(src)
    for b in rd:
        cids = b.column("category_id").to_pylist()
        for i, cid in enumerate(cids):
            if cid not in stat:
                continue
            s = stat[cid]
            caps = b.column("captions")[i].as_py() or []
            bricks = b.column("bricks")[i].as_py() or ""
            bb, zmax, n = bbox_of(bricks)
            s["n_struct"] += 1
            s["caps_per_struct"].append(len(caps))
            s["n_caps_distinct"].update(caps)
            s["n_bricks"].append(n)
            if bb:
                s["bbox"].append([bb[2] - bb[0], bb[3] - bb[1]])
            s["zmax"].append(zmax)

out = {}
for c, s in stat.items():
    nb = sorted(s["n_bricks"])
    out[c] = {
        "name": s["name"], "n_struct": s["n_struct"],
        "n_distinct_captions": len(s["n_caps_distinct"]),
        "captions_per_struct_mean": round(statistics.mean(s["caps_per_struct"]), 2) if s["caps_per_struct"] else None,
        "n_bricks": {"min": nb[0], "p25": nb[len(nb) // 4], "median": statistics.median(nb),
                     "p75": nb[3 * len(nb) // 4], "max": nb[-1], "mean": round(statistics.mean(nb), 1)},
        "zmax_median": statistics.median(s["zmax"]),
        "footprint_median": [statistics.median(x[0] for x in s["bbox"]), statistics.median(x[1] for x in s["bbox"])] if s["bbox"] else None,
        "top_captions": [c2 for c2, _ in s["n_caps_distinct"].most_common(40)],
        "n_top_captions": len([1 for _c, k in s["n_caps_distinct"].items() if k >= 2]),
    }
    print(f"{s['name']:10s} n={s['n_struct']:4d} distinct_caps={len(s['n_caps_distinct']):5d} "
          f"caps/struct={out[c]['captions_per_struct_mean']} bricks med={out[c]['n_bricks']['median']:.0f} "
          f"range={out[c]['n_bricks']['min']}-{out[c]['n_bricks']['max']} zmax_med={out[c]['zmax_median']}")

json.dump(out, open(os.path.join(DIAG, "dataset_stats.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("wrote dataset_stats.json")
