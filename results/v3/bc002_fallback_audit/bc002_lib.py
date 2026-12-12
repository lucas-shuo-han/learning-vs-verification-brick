"""BC-002 shared library: fallback boundary reconstruction, per-brick checks, layer verdicts.

Read-only w.r.t. frozen experiment outputs. Geometry follows brickexp/brick_reject.local_check
(H = x-span, W = y-span, one z level); connectivity follows the project's brick-graph rule
(footprint overlap + |dz| == 1, ground = z 0).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ABL = ROOT / "results" / "v3" / "physics_rule_ablation"
RUNS = ABL / "runs"

sys.path.insert(0, str(ROOT))
from brickexp.brick_reject import DIMS, G, LINE, local_check  # noqa: E402

N_Z = 20


def run_files():
    return sorted(RUNS.glob("eval_ruleab_*.jsonl"))


def parse_tag(tag: str):
    parts = tag.split("_")
    return parts[0], "_".join(parts[1:-1]), parts[-1].lstrip("s")


def load():
    rows = []
    for p in run_files():
        ck, cond, sd = parse_tag(p.stem.replace("eval_ruleab_", ""))
        for ln in open(p, encoding="utf-8"):
            if not ln.strip():
                continue
            r = json.loads(ln)
            r["_tag"] = p.stem.replace("eval_ruleab_", "")
            r["_ckpt"], r["_cond"], r["_seed"] = ck, cond, sd
            rows.append(r)
    return rows


def label_map():
    import csv
    m = {}
    with open(ABL / "per_sample.tsv", encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            m[r["prompt"]] = r["label"]
    return m


def outcome_map():
    import csv
    m = {}
    with open(ABL / "per_sample.tsv", encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            m[(r["key"].split("|")[0].replace("eval_ruleab_", ""), r["prompt"])] = r
    return m


def frozen_gurobi():
    return json.load(open(ABL / "gurobi_ablation.json", encoding="utf-8"))


# ---------------------------------------------------------------- geometry
def parse(cand):
    if not cand:
        return None
    m = LINE.fullmatch(cand.strip())
    if not m:
        return None
    h, w, x, y, z = map(int, m.groups())
    return h, w, x, y, z


def cells_of(hw):
    h, w, x, y, z = hw
    return {(i, j, z) for i in range(x, x + h) for j in range(y, y + w)}


def footprint(hw):
    h, w, x, y, z = hw
    return {(i, j) for i in range(x, x + h) for j in range(y, y + w)}


def in_grid(hw):
    h, w, x, y, z = hw
    return 0 <= x and 0 <= y and x + h <= G and y + w <= G and 0 <= z < N_Z


def brick_ok(cand, occ, support=True):
    """(flags dict) for one candidate at a given occ; mirrors local_check plus in-order collision."""
    hw = parse(cand)
    if hw is None:
        return {"fmt_ok": False, "dims_ok": False, "in_bounds": False,
                "collides": None, "unsupported": None, "cells": None}
    h, w, x, y, z = hw
    dims_ok = (h, w) in DIMS
    ib = in_grid(hw)
    cells = cells_of(hw) if dims_ok and ib else None
    coll = bool(cells & occ) if cells else None
    unsup = None
    if cells is not None and not coll:
        unsup = bool(z > 0 and not any((i, j, z - 1) in occ for (i, j) in footprint(hw)))
    return {"fmt_ok": True, "dims_ok": dims_ok, "in_bounds": ib,
            "collides": coll, "unsupported": unsup, "cells": cells}


def illegal(flags):
    return (not flags["fmt_ok"] or not flags["dims_ok"] or not flags["in_bounds"]
            or bool(flags.get("collides")) or bool(flags.get("unsupported")))


# ---------------------------------------------------------------- brick-graph connectivity
class DSU:
    def __init__(self, n):
        self.p = list(range(n))
        self.g = [False] * n

    def find(self, a):
        while self.p[a] != a:
            self.p[a] = self.p[self.p[a]]
            a = self.p[a]
        return a

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return ra
        if ra > rb:
            ra, rb = rb, ra
        self.p[rb] = ra
        self.g[ra] = self.g[ra] or self.g[rb]
        return ra

    def grounded(self, a):
        return self.g[self.find(a)]


def connect_flags(bricks):
    """For a list of (h,w,x,y,z) tuples, return list of bool: component contains a grounded brick.

    Edge = footprints overlap AND |dz| == 1 (the project's brick-graph rule).
    """
    d = DSU(len(bricks))
    fps = [footprint(b) for b in bricks]
    for i, bi in enumerate(bricks):
        if bi[4] == 0:
            d.g[i] = True
        for j in range(i):
            if abs(bi[4] - bricks[j][4]) != 1:
                continue
            if fps[i] & fps[j]:
                d.union(i, j)
        d.g[d.find(i)] = d.g[d.find(i)] or (bi[4] == 0)
    return [d.grounded(i) for i in range(len(bricks))]


def n_components(bricks):
    d = DSU(max(1, len(bricks)))
    fps = [footprint(b) for b in bricks]
    for i, bi in enumerate(bricks):
        for j in range(i):
            if abs(bi[4] - bricks[j][4]) != 1:
                continue
            if fps[i] & fps[j]:
                d.union(i, j)
    return len({d.find(i) for i in range(len(bricks))}) if bricks else 0


def floats_final(text_bricks):
    """Brick floats (R3) on the final structure: no cell directly above AND none directly below."""
    occ = set()
    for c in text_bricks:
        hw = parse(c)
        if hw:
            occ |= cells_of(hw)
    out = []
    for c in text_bricks:
        hw = parse(c)
        if hw is None:
            out.append(None)
            continue
        h, w, x, y, z = hw
        fp = footprint(hw)
        below = any((i, j, z - 1) in occ for (i, j) in fp) if z > 0 else False
        above = any((i, j, z + 1) in occ for (i, j) in fp)
        out.append(not (below or above))
    return out


# ---------------------------------------------------------------- layer verdicts
def layer_verdicts(named_text):
    """R1..R4 for a structure given as a list of lines. R5 is not computed here.

    R1 = format/dims/bounds/collision, R2 = below-support, R3 = brick_floats on the final
    structure, R4 = every brick in a component that reaches z==0 (project brick-graph rule).
    """
    occ = set()
    r1_first = None
    r1_bad = 0
    r2_bad = []
    ok_bricks = []
    for i, line in enumerate(named_text):
        f = brick_ok(line, occ)
        if not (f["fmt_ok"] and f["dims_ok"] and f["in_bounds"] and not f["collides"]):
            r1_bad += 1
            if r1_first is None:
                r1_first = i
        if f["unsupported"]:
            r2_bad.append(i)
        hw = parse(line)
        if hw is not None and f["dims_ok"] and f["in_bounds"] and f["cells"] is not None:
            ok_bricks.append((i, hw))
            occ |= f["cells"]
    fl = floats_final(named_text) if named_text else []
    r3_bad = [i for i, v in enumerate(fl) if v]
    hws = [hw for _, hw in ok_bricks]
    grounded = connect_flags(hws) if hws else []
    ungrounded = [ok_bricks[k][0] for k in range(len(hws)) if not grounded[k]]
    return {
        "n_lines": len(named_text),
        "n_parsed": len(ok_bricks),
        "r1_ok": r1_bad == 0 and len(ok_bricks) == len(named_text) and len(named_text) > 0,
        "r1_n_bad": r1_bad,
        "r1_first_bad": r1_first,
        "r2_ok": len(r2_bad) == 0,
        "r2_n_bad": len(r2_bad),
        "r2_first_bad": r2_bad[0] if r2_bad else None,
        "r3_ok": len(r3_bad) == 0,
        "r3_n_bad": len(r3_bad),
        "r3_first_bad": r3_bad[0] if r3_bad else None,
        "r4_ok": len(ungrounded) == 0 and len(hws) > 0,
        "r4_n_ungrounded": len(ungrounded),
        "r4_first_ungrounded": ungrounded[0] if ungrounded else None,
        "n_components": n_components(hws) if hws else 0,
        "n_bricks": len(named_text),
    }


# ---------------------------------------------------------------- boundary split
def split_row(r):
    """Return dict with prefix/suffix and the five PROTOCOL.md §1 assertions."""
    raw = [l for l in r["attempts"][0]["raw"].split("\n") if l.strip()]
    acc = [e["cand"] for e in r["log"] if e["res"] == "ok"]
    n_free = r["n_free_lines"]
    suffix = raw[len(acc):]
    ok = {
        "p1_prefix_matches": raw[:len(acc)] == acc,
        "p2_suffix_len_eq_n_free_lines": len(suffix) == n_free,
        "p3_join_reconstructs_raw": "\n".join(acc + suffix) == r["attempts"][0]["raw"],
        "p4_n_acc_eq_accepted_log": len(acc) == sum(1 for e in r["log"] if e["res"] == "ok"),
        "p5_fallback_step_eq_prefix_len": (r["fallback_step"] == len(acc)),
    }
    return {"prefix": acc, "suffix": suffix, "ok": ok, "all_ok": all(ok.values())}
