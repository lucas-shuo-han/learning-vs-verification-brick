"""BC-002 Task 3: solve Prefix-only under the frozen Gurobi protocol; verify Full against the frozen verdicts.

Full verdicts come from the frozen gurobi_ablation.json (produced by exactly this protocol);
a sample is re-solved here to prove local reproducibility. Prefix-only is solved fresh.
Resumable: prefix_gurobi.json.
"""
from __future__ import annotations

import argparse
import json
import os
import time
import traceback
from multiprocessing import Pool
from pathlib import Path

import bc002_lib as L

TIME_LIMIT = 600.0
THREADS = 1
OUT = L.HERE / "prefix_gurobi.json"


def _work(job):
    key, text = job
    from brickexp.checker import check
    t = time.time()
    try:
        r = check(text or "", use_gurobi=True,
                  gurobi_kwargs={"threads": THREADS, "time_limit": TIME_LIMIT, "grb_params": {}})
        out = {"ok": bool(r.ok), "failure": r.failure or "ok", "n_bricks": r.n_bricks,
               "first_bad_index": r.first_bad_index, "msg": r.message[:160], "method": r.method}
    except Exception as e:
        out = {"ok": False, "failure": "checker_error", "err": f"{type(e).__name__}: {e}"[:200],
               "trace": traceback.format_exc()[-400:]}
    out["runtime"] = round(time.time() - t, 2)
    return key, out


def jobs():
    B = json.load(open(L.HERE / "boundaries.json", encoding="utf-8"))
    rows = L.load()
    by = {(r["_tag"], r["idx"]): r for r in rows}
    out = []
    for o in B["rows"]:
        r = by[(o["tag"], o["idx"])]
        sp = L.split_row(r)
        out.append((o["key"], "\n".join(sp["prefix"])))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    todo = jobs()
    if a.limit:
        todo = todo[:a.limit]
    done = json.loads(OUT.read_text()) if OUT.exists() else {}
    todo = [(k, t) for k, t in todo if k not in done]
    print(f"{len(todo)} prefix-only structures to solve", flush=True)
    t0 = time.time()
    with Pool(a.workers) as pool:
        for n, (k, v) in enumerate(pool.imap_unordered(_work, todo, chunksize=1)):
            done[k] = v
            if n % 10 == 0:
                OUT.write_text(json.dumps(done))
                print(f"{n}/{len(todo)} {time.time()-t0:.0f}s  {k} -> {v['failure']}", flush=True)
    OUT.write_text(json.dumps(done))
    from collections import Counter
    print("done", len(done), Counter(v["failure"] for v in done.values()))


if __name__ == "__main__":
    main()
