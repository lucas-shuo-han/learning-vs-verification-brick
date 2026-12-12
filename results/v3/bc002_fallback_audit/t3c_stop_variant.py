"""BC-002 Task 3c: sensitivity variant — structure truncated at the first illegal fallback brick.

Same frozen protocol. Structures that are byte-identical to an already-solved text (the plain
prefix, or the full structure) reuse that verdict instead of re-solving.
"""
from __future__ import annotations

import hashlib
import json
from multiprocessing import Pool

import bc002_lib as L
from t3_gurobi import _work

OUT = L.HERE / "stop_gurobi.json"


def main():
    B = json.load(open(L.HERE / "boundaries.json", encoding="utf-8"))
    frozen = L.frozen_gurobi()
    pre = json.load(open(L.HERE / "prefix_gurobi.json", encoding="utf-8"))
    rows = L.load()
    by = {(r["_tag"], r["idx"]): r for r in rows}

    fib = {}
    for ln in open(L.HERE / "fallback_bricks.tsv", encoding="utf-8"):
        p = ln.rstrip("\n").split("\t")
        if p[0] == "key":
            continue
        if p[COLS.index("is_fib")] == "1":
            fib[(p[COLS.index("tag")], int(p[COLS.index("idx")]))] = int(p[COLS.index("k")])

    done = json.loads(OUT.read_text()) if OUT.exists() else {}
    todo, reuse = [], {}
    for o in B["rows"]:
        r = by[(o["tag"], o["idx"])]
        sp = L.split_row(r)
        te = (o["tag"], o["idx"])
        txt = "\n".join(sp["prefix"] + sp["suffix"][:fib[te]]) if te in fib else r["attempts"][0]["raw"]
        # same text as the plain prefix?
        if txt == "\n".join(sp["prefix"]) and o["key"] in pre:
            reuse[o["key"]] = dict(pre[o["key"]], reused="prefix")
            continue
        if te not in fib:
            reuse[o["key"]] = {"ok": frozen[o["key"]]["ok"], "failure": frozen[o["key"]]["failure"],
                               "n_bricks": frozen[o["key"]].get("n_bricks"),
                               "first_bad_index": frozen[o["key"]].get("first_bad_index"),
                               "msg": "full structure (no illegal suffix brick)", "method": "gurobi",
                               "runtime": 0.0, "reused": "full"}
            continue
        if o["key"] in done:
            continue
        todo.append((o["key"], txt))

    print(f"{len(todo)} stop-variant structures to solve, {len(reuse)} reused", flush=True)
    if todo:
        with Pool(4) as pool:
            for n, (k, v) in enumerate(pool.imap_unordered(_work, todo, chunksize=1)):
                done[k] = v
                if n % 10 == 0:
                    OUT.write_text(json.dumps(done))
    done.update(reuse)
    OUT.write_text(json.dumps(done))
    from collections import Counter
    print("done", len(done), Counter(v["failure"] for v in done.values()))


COLS = ["key", "tag", "ckpt", "seed", "idx", "label", "reason", "k", "cand", "dims", "x", "y", "z",
        "fmt_ok", "dims_ok", "in_bounds", "collides", "collides_with_prefix", "unsupported",
        "floats_final", "grounded_at_insert", "grounded_final", "dup_in_suffix", "dup_of_prefix",
        "is_fib", "illegal"]

if __name__ == "__main__":
    main()
