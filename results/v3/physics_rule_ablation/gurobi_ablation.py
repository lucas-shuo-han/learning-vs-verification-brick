"""Corrected unified Gurobi protocol for the 2026-11-29 rule ablation.

Difference from the frozen `results/v3/pipeline.py`:
  * frozen: `check(use_gurobi=True)` with the project default `NumericFocus=3`, 30 s cap.
  * here:   `check(use_gurobi=True, gurobi_kwargs={"threads": 1, "time_limit": 600, "grb_params": {}})`
            -- Gurobi defaults, one thread, generous limit.  This is the protocol the audit
            validated (physics_rule_audit/numeric_recheck.py) and the one the 2026-11-29 research
            decision adopts.  Every solve is single-threaded so that concurrent solves on a loaded
            machine cannot manufacture false verdicts.

  python results/v3/physics_rule_ablation/gurobi_ablation.py --workers 10
Writes gurobi_ablation.json next to this file; resumable; nothing frozen is touched.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import traceback
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
RUNS = Path(os.environ["ABL_RUNS"]) if os.environ.get("ABL_RUNS") else HERE / "runs"

TIME_LIMIT = 600.0
THREADS = 1


def _init():
    from brickexp.checker import gurobi_available
    gurobi_available()


def _work(job):
    key, text = job
    from brickexp.checker import check
    t = time.time()
    try:
        r = check(text or "", use_gurobi=True,
                  gurobi_kwargs={"threads": THREADS, "time_limit": TIME_LIMIT, "grb_params": {}})
        out = {"ok": bool(r.ok), "failure": r.failure or "ok", "n_bricks": r.n_bricks,
               "first_bad_index": r.first_bad_index, "msg": r.message[:160]}
    except Exception as e:
        out = {"ok": False, "failure": "checker_error", "err": f"{type(e).__name__}: {e}"[:200],
               "trace": traceback.format_exc()[-400:]}
    out["runtime"] = round(time.time() - t, 2)
    return key, out


def items():
    """key = '<stem>|<structure_id>', text = the frozen generation output."""
    out = []
    for f in sorted(RUNS.glob("eval_ruleab_*.jsonl")):
        stem = f.stem
        for ln in f.read_text(encoding="utf8").splitlines():
            if not ln.strip():
                continue
            r = json.loads(ln)
            raw = r["attempts"][0]["raw"] if "attempts" in r else r.get("raw", "")
            out.append((f"{stem}|{r['structure_id']}", raw))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--out", default=str(HERE / "gurobi_ablation.json"))
    a = ap.parse_args()
    todo = items()
    p = Path(a.out)
    done = json.loads(p.read_text()) if p.exists() else {}
    todo = [(k, t) for k, t in todo if k not in done]
    print(f"{len(todo)} to solve -> {p}", flush=True)
    t0 = time.time()
    with Pool(a.workers, initializer=_init) as pool:
        for n, (k, v) in enumerate(pool.imap_unordered(_work, todo, chunksize=1)):
            done[k] = v
            if n % 25 == 0:
                p.write_text(json.dumps(done))
                el = time.time() - t0
                print(f"{n}/{len(todo)} {el:.0f}s eta {el / max(n, 1) * (len(todo) - n):.0f}s", flush=True)
    p.write_text(json.dumps(done))
    from collections import Counter
    print("done", len(done), Counter(v["failure"] for v in done.values()), flush=True)


if __name__ == "__main__":
    main()
