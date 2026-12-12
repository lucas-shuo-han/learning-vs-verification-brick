# -*- coding: utf-8 -*-
"""S9: render the dataset reference structures with the frozen renderer (CPU only).

Writes diag/refs_render/<structure_id>.png and diag/ex_render/<category>/<id>.png
"""
import json, os, sys, time

ROOT = (__import__("os").environ.get("BRICK_ROOT", __import__("os").getcwd()) + "")
sys.path.insert(0, ROOT)
from tools.render4 import render4  # noqa: E402

DIAG = os.path.join(ROOT, r"results\v3\bc003_blind_semantic\diag")
REFS = json.load(open(os.path.join(DIAG, "refs.json"), encoding="utf-8"))
OUT = os.path.join(DIAG, "refs_render")
EXO = os.path.join(DIAG, "ex_render")
os.makedirs(OUT, exist_ok=True)
os.makedirs(EXO, exist_ok=True)

t0 = time.time()
status = {}
for sid, r in REFS["pairs"].items():
    p = os.path.join(OUT, sid + ".png")
    status[sid] = render4(r["bricks"], p)
    print(f"{sid} bricks={status[sid]['drawn']:4d} bad={status[sid]['bad_dims']} oob={status[sid]['out_of_grid']} "
          f"overlap={status[sid]['overlap_cells']} {time.time()-t0:5.1f}s", flush=True)

for cid, items in REFS["exemplars"].items():
    d = os.path.join(EXO, cid)
    os.makedirs(d, exist_ok=True)
    for r in items:
        p = os.path.join(d, r["structure_id"] + ".png")
        st = render4(r["bricks"], p)
        print(f"  ex {cid} {r['structure_id'][:8]} bricks={st['drawn']} {time.time()-t0:5.1f}s", flush=True)

json.dump(status, open(os.path.join(DIAG, "refs_render_status.json"), "w"), indent=1)
print("done", round(time.time() - t0, 1), "s")
