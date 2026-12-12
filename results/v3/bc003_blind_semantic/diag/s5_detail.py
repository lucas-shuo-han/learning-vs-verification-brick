# -*- coding: utf-8 -*-
"""S5: print terminal-step detail + counterfactuals for the 9 observed pairs."""
import json, os, collections

DIAG = (__import__("os").environ.get("BRICK_ROOT", __import__("os").getcwd()) + "/results/v3/bc003_blind_semantic/diag")
T = json.load(open(os.path.join(DIAG, "traj.json"), encoding="utf-8"))
OBS = ["P0%d" % i for i in range(1, 10)]

for pid in OBS:
    d = T[pid]
    cf = d["cf"]
    print("=" * 100)
    print(f"{pid}  {d['prompt']}")
    print(f"  stop={d['stop_reason']}  accepted={d['n_accepted']}  rejected={d['n_rejected']}  "
          f"free_lines={d['n_free_lines']}  final_failure={d['final_failure']}")
    print(f"  rej reason over whole run: {d['rej_hist']}")
    print(f"  terminal tries: n={d['n_term_tries']} reasons={d['term_hist']}")
    print(f"  counterfactual of terminal candidates: n={cf['n']} same_z_ok={cf['same']} "
          f"z-1_ok={cf['z_minus1_ok']} z+1_ok={cf['z_plus1_ok']} either={cf['any_shift_ok']}")
    pg, rg = d["prefix_geom"], d["ref_geom"]
    print(f"  prefix: n={pg.get('n')} zmax={pg.get('zmax')} bbox={pg.get('bbox')} top_bricks={pg.get('n_top_bricks')}")
    print(f"  ref   : n={rg.get('n')} zmax={rg.get('zmax')} bbox={rg.get('bbox')} top_bricks={rg.get('n_top_bricks')}")
    print("  unique terminal candidates:")
    seen = collections.Counter()
    for r in d["term_rows"]:
        k = (r["cand"],)
        seen[k] += 1
    for (c,), n in seen.most_common(12):
        r = next(x for x in d["term_rows"] if x["cand"] == c)
        extra = ""
        if "hw" in r:
            extra = f" z+1ok={r.get('z_plus1_ok')} z-1ok={r.get('z_minus1_ok')} blockers={r.get('n_blocking_bricks',0)}"
        print(f"    x{n:2d} {c!r:26s} res={r['res']:12s}{extra}")
    if len(seen) < d["n_term_tries"]:
        print(f"    (distinct candidates {len(seen)} / {d['n_term_tries']} tries)")
