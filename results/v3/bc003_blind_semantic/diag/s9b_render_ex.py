# -*- coding: utf-8 -*-
"""S9b: render only the exemplars needed for the diagnosis (jar / tower / bus)."""
import json, os, sys, time

ROOT = (__import__("os").environ.get("BRICK_ROOT", __import__("os").getcwd()) + "")
sys.path.insert(0, ROOT)
from tools.render4 import render4  # noqa: E402

DIAG = os.path.join(ROOT, r"results\v3\bc003_blind_semantic\diag")
REFS = json.load(open(os.path.join(DIAG, "refs.json"), encoding="utf-8"))
EXO = os.path.join(DIAG, "ex_render")
NEED = {"03593526": "jar", "04460130": "tower", "02924116": "bus"}

t0 = time.time()
for cid, name in NEED.items():
    d = os.path.join(EXO, cid)
    os.makedirs(d, exist_ok=True)
    for r in REFS["exemplars"].get(cid, []):
        p = os.path.join(d, r["structure_id"] + ".png")
        if os.path.exists(p):
            print("skip", cid, r["structure_id"][:8], flush=True)
            continue
        st = render4(r["bricks"], p)
        print(f"{name} {r['structure_id'][:8]} bricks={st['drawn']} {time.time()-t0:5.1f}s", flush=True)
print("done", round(time.time() - t0, 1), "s", flush=True)
