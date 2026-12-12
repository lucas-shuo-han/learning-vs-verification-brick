"""BC-002 Task 3b: re-solve a deterministic sample of Full structures to confirm the frozen
gurobi_ablation.json verdicts are reproducible with the same protocol on this machine.
"""
from __future__ import annotations

import hashlib
import json
from multiprocessing import Pool

import bc002_lib as L
from t3_gurobi import _work

N = 40


def main():
    B = json.load(open(L.HERE / "boundaries.json", encoding="utf-8"))
    frozen = L.frozen_gurobi()
    rows = L.load()
    by = {(r["_tag"], r["idx"]): r for r in rows}

    keys = sorted(B["rows"], key=lambda o: hashlib.sha256(o["key"].encode()).hexdigest())
    sample = [o for o in B["rows"] if frozen.get(o["key"], {}).get("ok")]
    for o in keys:
        if len(sample) >= N:
            break
        if o not in sample:
            sample.append(o)

    jobs = [(o["key"], by[(o["tag"], o["idx"])]["attempts"][0]["raw"]) for o in sample]
    with Pool(4) as pool:
        res = dict(pool.imap_unordered(_work, jobs, chunksize=1))

    same = sum(1 for k, v in res.items() if v["failure"] == frozen[k]["failure"] and v["ok"] == frozen[k]["ok"])
    out = {"n": len(res), "n_agree": same, "n_disagree": len(res) - same,
           "sample_keys": sorted(res),
           "frozen": {k: {"ok": frozen[k]["ok"], "failure": frozen[k]["failure"],
                          "n_bricks": frozen[k].get("n_bricks")} for k in res},
           "resolved": res}
    json.dump(out, open(L.HERE / "full_resolve_check.json", "w", encoding="utf-8"), indent=1)
    print(json.dumps({k: out[k] for k in ("n", "n_agree", "n_disagree")}, indent=1))
    bad = [k for k, v in res.items() if v["failure"] != frozen[k]["failure"]]
    print("mismatches:", bad)


if __name__ == "__main__":
    main()
