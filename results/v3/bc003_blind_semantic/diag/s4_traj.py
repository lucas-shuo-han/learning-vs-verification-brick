# -*- coding: utf-8 -*-
"""S4: generation-trajectory autopsy for the 20 BC-003 pairs (focus on the 9 that were reviewed).

Read-only over frozen run logs. Rebuilds prefix, the rejecting step, every rejected candidate,
and tests a few counterfactuals that are decidable offline:

  Q1  at the stopping step, how many tries, and are they near-duplicates of each other?
  Q2  what does the model keep proposing? (the brick it cannot place)
  Q3  why is it illegal? (format/dims/oob/collision/unsupported)
  Q4  would the *same* (H,W,x,y) one level higher have been legal?  -> vertical off-by-one test
  Q5  how big is the prefix vs the dataset reference (bricks / bbox / layers)?
"""
from __future__ import annotations
import json, os, sys, collections

ROOT = (__import__("os").environ.get("BRICK_ROOT", __import__("os").getcwd()) + "")
BC2 = os.path.join(ROOT, r"results\v3\bc002_fallback_audit")
sys.path.insert(0, BC2)
import bc002_lib as L  # noqa: E402

V3 = os.path.join(ROOT, "results", "v3")
DIAG = os.path.join(V3, "bc003_blind_semantic", "diag")
BK = json.load(open(os.path.join(V3, "bc003_blind_semantic", "blind_key.json"), encoding="utf-8"))["pairs"]
REFS = json.load(open(os.path.join(DIAG, "refs.json"), encoding="utf-8"))

runs = {}
for fn in os.listdir(os.path.join(V3, "physics_rule_ablation", "runs")):
    tag = fn.replace("eval_ruleab_", "").replace(".jsonl", "")
    for line in open(os.path.join(V3, "physics_rule_ablation", "runs", fn), encoding="utf-8"):
        if line.strip():
            r = json.loads(line)
            runs[(tag, r["structure_id"])] = r


def occ_of(lines):
    occ = set()
    for c in lines:
        hw = L.parse(c)
        if hw and L.in_grid(hw):
            occ |= L.cells_of(hw)
    return occ


def try_candidate(cand, occ):
    """Replicate local_check with support=True; return (res, cells, blockers)."""
    hw = L.parse(cand)
    if hw is None:
        return "format", None, []
    h, w, x, y, z = hw
    if (h, w) not in L.DIMS:
        return "dims", None, []
    if not L.in_grid(hw):
        return "out_of_bounds", None, []
    cells = L.cells_of(hw)
    hit = cells & occ
    if hit:
        return "collision", cells, sorted(hit)
    if z > 0 and not any((i, j, z - 1) in occ for (i, j) in L.footprint(hw)):
        return "unsupported", cells, []
    return "ok", cells, []


def geom(lines):
    hws = [hw for hw in (L.parse(c) for c in lines) if hw and L.in_grid(hw)]
    if not hws:
        return {"n": 0}
    zs = collections.Counter(hw[4] for hw in hws)
    xs = [hw[2] for hw in hws]; ys = [hw[3] for hw in hws]
    xe = [hw[2] + hw[0] for hw in hws]; ye = [hw[3] + hw[1] for hw in hws]
    top = max(zs)
    return {"n": len(hws), "zmax": top, "layers": dict(sorted(zs.items())),
            "bbox": [min(xs), min(ys), max(xe), max(ye)],
            "n_top_bricks": zs[top],
            "dims": dict(collections.Counter("%dx%d" % (hw[0], hw[1]) for hw in hws).most_common())}


out = {}
for pid in sorted(BK):
    b = BK[pid]
    tag = b["key"].split("|")[0].replace("eval_ruleab_", "")
    sid = b["key"].split("|")[1]
    r = runs[(tag, sid)]
    acc, rej, eos = [], [], []
    for e in r["log"]:
        if e["res"] == "ok":
            acc.append(e)
        elif e["res"] == "eos":
            eos.append(e)
        else:
            rej.append(e)
    prefix = [e["cand"] for e in acc]
    # the terminal (stopping) step = last accepted step index (= number of accepted bricks)
    term_step = len(prefix)
    term = [e for e in rej if e["step"] == term_step]
    res_hist = collections.Counter(e["res"] for e in rej)
    term_hist = collections.Counter(e["res"] for e in term)

    occ = occ_of(prefix)
    # counterfactual table for terminal-step candidates
    cf = {"same": 0, "z_plus1_ok": 0, "z_minus1_ok": 0, "any_shift_ok": 0, "n": 0}
    term_rows = []
    for e in term:
        hw = L.parse(e["cand"])
        res, cells, blockers = try_candidate(e["cand"], occ)
        row = {"cand": e["cand"], "res": res, "try": e["try"], "T": round(e.get("T", 0), 3)}
        if hw:
            h, w, x, y, z = hw
            row["hw"] = [h, w, x, y, z]
            if cells:
                row["n_block_cells"] = len(blockers)
                bi = [i for i, c in enumerate(prefix)
                      if (L.parse(c) and L.cells_of(L.parse(c)) & set(blockers))]
                row["blocked_by_bricks"] = bi[:8]
                row["n_blocking_bricks"] = len(bi)
            # z+1 counterfactual
            for dz, name in ((+1, "z_plus1_ok"), (-1, "z_minus1_ok")):
                alt = "%dx%d (%d,%d,%d)" % (h, w, x, y, z + dz)
                r2, _, _ = try_candidate(alt, occ)
                row[name] = (r2 == "ok")
            cf["n"] += 1
            if res == "ok":
                cf["same"] += 1
            cf["z_plus1_ok"] += bool(row.get("z_plus1_ok"))
            cf["z_minus1_ok"] += bool(row.get("z_minus1_ok"))
            cf["any_shift_ok"] += bool(row.get("z_plus1_ok") or row.get("z_minus1_ok"))
        term_rows.append(row)

    ref = REFS["pairs"].get(sid)
    ref_lines = [l for l in ref["bricks"].split("\n") if l.strip()] if ref else []
    out[pid] = {
        "pair": pid, "tag": tag, "structure_id": sid, "prompt": b["prompt"], "true_label": b["true_label"],
        "side_A": b["side_A"], "side_B": b["side_B"],
        "stop_reason": r.get("fallback_reason"), "end": r.get("end"),
        "n_accepted": len(prefix), "n_rejected": len(rej), "n_eos": len(eos),
        "n_free_lines": r.get("n_free_lines"), "n_bricks_final": r.get("n_bricks"),
        "final_failure": r.get("final_failure"),
        "rej_hist": dict(res_hist), "term_hist": dict(term_hist), "n_term_tries": len(term),
        "cf": cf,
        "prefix_geom": geom(prefix),
        "suffix_geom": geom(prefix + [e["cand"] for e in rej if e["step"] == term_step][:1]),
        "ref_n_bricks": len([l for l in ref_lines if L.parse(l)]),
        "ref_geom": geom(ref_lines),
        "term_rows": term_rows,
    }
    print(f"{pid} {b['prompt'][:40]:42s} stop={r.get('fallback_reason')} acc={len(prefix):4d} rej={len(rej):3d} "
          f"term_tries={len(term):2d} term={dict(term_hist)} | ref_n={len(ref_lines)}")

json.dump(out, open(os.path.join(DIAG, "traj.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\nwrote", os.path.join(DIAG, "traj.json"))
