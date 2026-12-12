"""BC-002B Task 2: render 175 prefix + 175 full with the frozen renderer (tools/render4.py).

Fixed 20^3 world box, fixed four views, no per-structure scaling. Writes renders/ and render_status.json.
Nothing outside this directory is touched.
"""
from __future__ import annotations

import argparse
import json
import sys
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tools"))

REN = HERE / "renders"


def _one(job):
    key, kind, text = job
    from render4 import render4
    p = REN / f"{key.replace('|', '__')}__{kind}.png"
    st = render4(text or "", p)
    return f"{key}|{kind}", st


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    REN.mkdir(exist_ok=True)
    samples = [json.loads(l) for l in open(HERE / "samples.jsonl", encoding="utf-8")]
    P = HERE / "render_status.json"
    done = json.loads(P.read_text()) if P.exists() else {}
    todo = []
    for s in samples:
        for kind, col in (("prefix", "prefix_text"), ("full", "full_text")):
            k = f"{s['key']}|{kind}"
            if k not in done:
                todo.append((s["key"], kind, s[col]))
    print(len(todo), "to render", flush=True)
    with Pool(a.workers) as pool:
        for n, (k, st) in enumerate(pool.imap_unordered(_one, todo, chunksize=4)):
            done[k] = st
            if n % 40 == 0:
                P.write_text(json.dumps(done))
                print(n, flush=True)
    P.write_text(json.dumps(done))
    print("done", len(done), "renderable", sum(1 for v in done.values() if v.get("renderable")))
    bad = {k: v for k, v in done.items() if not v.get("renderable")}
    print("unrenderable:", len(bad), list(bad)[:5])


if __name__ == "__main__":
    main()
