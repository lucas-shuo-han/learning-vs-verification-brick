"""Frozen two-judge slice (ai_review9 5.5): VLM30 prompts x M1 {ep1,ep5} x B{0,1,10,50} x seed0 (240) + M2 final42 x B{0,50} x seed0 (84)
+ the same 10 dataset anchors as recog_p7/p8/ST1 (re-rendered with render4). Images copied under fresh blind ids into
judge_slice/b<k>/ batches of <=84 so each judge agent reads one batch. Non-renderable outputs are not shown and are counted
as 'not recognized' in the analysis (they stay in the denominator)."""
import json, random, shutil, sys
from pathlib import Path
O = Path(__file__).parent; R = O.parents[1]; sys.path.insert(0, str(R)); sys.path.insert(0, str(R / "tools"))
from render4 import render4
from brickexp.data import load_split
D = O / "judge_slice"; D.mkdir(exist_ok=True)
vlm = set(json.load(open(O / "manifests/vlm30.json"))["idx"])
ev = {json.loads(l)["structure_id"]: json.loads(l)["idx"] for l in open(R / "data/splits/eval90.jsonl", encoding="utf8")}
RN = json.load(open(O / "render.json")); items = []
for ck in ("snap_237", "snap_1185"):
    for B in (0, 1, 10, 50):
        for r in map(json.loads, open(O / f"eval_m1_{ck}_B{B}_s0.jsonl", encoding="utf8")):
            if ev[r["structure_id"]] in vlm: items.append(f"eval_m1_{ck}_B{B}_s0|{r['structure_id']}")
for B in (0, 50):
    for r in map(json.loads, open(O / f"eval_m2_snap_1185_B{B}_s0.jsonl", encoding="utf8")): items.append(f"eval_m2_snap_1185_B{B}_s0|{r['structure_id']}")
test = {r["structure_id"]: r for r in load_split("test")}
anchors = [m for m in json.load(open(R / "results/v2/recog_p7/mapping_DO_NOT_READ.json")) if m["group"] == "dataset"]
(D / "anchor_img").mkdir(exist_ok=True)
for m in anchors: render4(test[m["structure_id"]]["bricks"], D / "anchor_img" / f"{m['structure_id']}.png")
show = [("gen", k) for k in items if RN.get(k, {}).get("renderable")] + [("anchor", m["structure_id"]) for m in anchors]
rng = random.Random(4711); rng.shuffle(show); ids = rng.sample(range(10**6), len(show)); M = []
for n, ((g, k), i) in enumerate(zip(show, ids)):
    b = f"img_{i:06d}"; bd = D / f"b{n // 84}"; bd.mkdir(exist_ok=True)
    src = O / "img" / (k.replace("|", "__") + ".png") if g == "gen" else D / ("anchor_img") / f"{k}.png"
    shutil.copy(src, bd / f"{b}.png"); M.append({"blind_id": b, "group": g, "key": k, "batch": n // 84})
json.dump(items, open(D / "slice_keys.json", "w"))
json.dump(M, open(D / "mapping_DO_NOT_READ.json", "w"), indent=1)
print(len(items), "slice outputs;", sum(g == "gen" for g, _ in show), "renderable shown;", len(anchors), "anchors;", (len(show) + 83) // 84, "batches")
