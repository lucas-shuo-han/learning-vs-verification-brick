"""BC-002 Task 2: per-brick audit of every fallback (unchecked) brick.

Writes fallback_bricks.tsv (one row per suffix brick) and brick_summary.json.
"""
from __future__ import annotations

import json
from collections import Counter

import bc002_lib as L

rows = L.load()
lab = L.label_map()
B = json.load(open(L.HERE / "boundaries.json", encoding="utf-8"))
keep = {o["tag"] + "|" + str(o["idx"]): o for o in B["rows"]}

COLS = ["key", "tag", "ckpt", "seed", "idx", "label", "reason", "k", "cand", "dims", "x", "y", "z",
        "fmt_ok", "dims_ok", "in_bounds", "collides", "collides_with_prefix", "unsupported",
        "floats_final", "grounded_at_insert", "grounded_final", "dup_in_suffix", "dup_of_prefix",
        "is_fib", "illegal"]
out = []
summary = {"n_structures": 0, "n_suffix_bricks": 0, "viol": Counter(), "fib_type": Counter(),
           "struct_with_fib": 0, "struct_clean": 0}

for r in rows:
    if not r["n_free_lines"]:
        continue
    k0 = r["_tag"] + "|" + str(r["idx"])
    if k0 not in keep:
        continue
    sp = L.split_row(r)
    if not sp["all_ok"]:
        continue
    pre, suf = sp["prefix"], sp["suffix"]
    full = pre + suf
    summary["n_structures"] += 1
    summary["n_suffix_bricks"] += len(suf)

    # occ of the prefix alone
    occ_pre = set()
    hw_pre = []
    for c in pre:
        hw = L.parse(c)
        if hw:
            hw_pre.append(hw)
            occ_pre |= L.cells_of(hw)

    # floats on the final structure
    fl = L.floats_final(full)

    # one DSU pass over prefix+suffix, recording groundedness at insertion and at the end
    bricks = []
    for c in pre + suf:
        hw = L.parse(c)
        bricks.append(hw)
    d = L.DSU(len(bricks))
    fps = [L.footprint(b) if b else set() for b in bricks]
    for i, b in enumerate(bricks):
        if b is None:
            continue
        if b[4] == 0:
            d.g[i] = True
        for j in range(i):
            if bricks[j] is None or abs(b[4] - bricks[j][4]) != 1:
                continue
            if fps[i] & fps[j]:
                d.union(i, j)
        d.g[d.find(i)] = d.g[d.find(i)] or (b[4] == 0)
    grounded_at = [d.grounded(i) for i in range(len(bricks))]

    occ = set(occ_pre)
    seen_suf = set()
    seen_pre = set(pre)
    fib = None
    for k, c in enumerate(suf):
        f = L.brick_ok(c, occ)
        hw = L.parse(c)
        coll_pre = bool(f["cells"] & occ_pre) if f["cells"] else None
        bad = L.illegal(f)
        if bad and fib is None:
            fib = k
        gi = len(pre) + k
        row = {
            "key": k0, "tag": r["_tag"], "ckpt": r["_ckpt"], "seed": r["_seed"], "idx": r["idx"],
            "label": lab.get(r["structure_id"], "?"), "reason": r["fallback_reason"], "k": k,
            "cand": c, "dims": f"{hw[0]}x{hw[1]}" if hw else "", "x": hw[2] if hw else "",
            "y": hw[3] if hw else "", "z": hw[4] if hw else "",
            "fmt_ok": int(f["fmt_ok"]), "dims_ok": int(f["dims_ok"] or 0), "in_bounds": int(f["in_bounds"] or 0),
            "collides": int(bool(f["collides"])), "collides_with_prefix": int(bool(coll_pre)),
            "unsupported": int(bool(f["unsupported"])),
            "floats_final": int(bool(fl[len(pre) + k])),
            "grounded_at_insert": int(bool(grounded_at[gi])),
            "grounded_final": int(bool(d.grounded(gi))),
            "dup_in_suffix": int(c in seen_suf), "dup_of_prefix": int(c in seen_pre),
            "is_fib": 0, "illegal": int(bad),
        }
        if f["cells"]:
            occ |= f["cells"]
        seen_suf.add(c)
        out.append(row)
        if bad:
            summary["viol"]["illegal"] += 1
            if not f["fmt_ok"]:
                summary["viol"]["format"] += 1
            if not f["dims_ok"]:
                summary["viol"]["dims"] += 1
            if not f["in_bounds"]:
                summary["viol"]["out_of_bounds"] += 1
            if f["collides"]:
                summary["viol"]["collision"] += 1
            if f["unsupported"]:
                summary["viol"]["unsupported"] += 1
        for kk in ("collides", "unsupported", "floats_final", "dup_in_suffix", "dup_of_prefix"):
            if row[kk]:
                summary["viol"][kk + "_bricks"] += 1
        if not row["grounded_at_insert"]:
            summary["viol"]["ungrounded_at_insert"] += 1
    if fib is not None:
        summary["struct_with_fib"] += 1
        out[-(len(suf) - fib)]["is_fib"] = 1
        fr = out[-(len(suf) - fib)]
        if fr["is_fib"]:
            if not fr["fmt_ok"]:
                summary["fib_type"]["format"] += 1
            elif not fr["dims_ok"]:
                summary["fib_type"]["dims"] += 1
            elif not fr["in_bounds"]:
                summary["fib_type"]["out_of_bounds"] += 1
            elif fr["collides"]:
                summary["fib_type"]["collision"] += 1
            elif fr["unsupported"]:
                summary["fib_type"]["unsupported"] += 1
    else:
        summary["struct_clean"] += 1

with open(L.HERE / "fallback_bricks.tsv", "w", encoding="utf-8", newline="") as fh:
    fh.write("\t".join(COLS) + "\n")
    for d0 in out:
        fh.write("\t".join(str(d0.get(c, "")) for c in COLS) + "\n")

summary["viol"] = dict(summary["viol"])
summary["fib_type"] = dict(summary["fib_type"])
json.dump(summary, open(L.HERE / "brick_summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(summary, ensure_ascii=False, indent=1))
