"""BC-001 shared library: load frozen rule-ablation logs, replay occ, classify retries.

Read-only w.r.t. the frozen experiment outputs. All geometry follows
brickexp/brick_reject.py's local_check exactly (H = x-span, W = y-span, single z level).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]          # .../RLtheLEGO
ABL = ROOT / "results" / "v3" / "physics_rule_ablation"
RUNS = ABL / "runs"
OUT = Path(__file__).resolve().parent

sys.path.insert(0, str(ROOT))
from brickexp.brick_reject import DIMS, G, LINE, local_check  # noqa: E402

R_TRIES = 32
BUDGET = 50
N_Z = 20


# ---------------------------------------------------------------- loading
def run_files():
    return sorted(RUNS.glob("eval_ruleab_*.jsonl"))


def tag_of(p: Path) -> str:
    return p.stem.replace("eval_ruleab_", "")


def parse_tag(tag: str):
    """ep1_B50_nosup_s0 -> ('ep1','B50_nosup','0');  ep5_B0_s2 -> ('ep5','B0','2')"""
    parts = tag.split("_")
    ckpt, seed = parts[0], parts[-1].lstrip("s")
    cond = "_".join(parts[1:-1])
    return ckpt, cond, seed


def load():
    rows = []
    for p in run_files():
        ckpt, cond, seed = parse_tag(tag_of(p))
        for line in open(p, encoding="utf-8"):
            if not line.strip():
                continue
            r = json.loads(line)
            r["_file"] = p.name
            r["_tag"] = tag_of(p)
            r["_ckpt"] = ckpt
            r["_cond"] = cond
            r["_seed"] = seed
            rows.append(r)
    return rows


def label_map():
    """prompt uuid -> category label, from per_sample.tsv (read-only)."""
    import csv
    m = {}
    with open(ABL / "per_sample.tsv", encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            m[r["prompt"]] = r["label"]
    return m


def outcome_map():
    """(tag, structure_id) -> dict of frozen outcome fields."""
    import csv
    m = {}
    with open(ABL / "per_sample.tsv", encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            m[(r["key"].split("|")[0].replace("eval_ruleab_", ""), r["prompt"])] = r
    return m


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


def gap_between(A, B):
    """Chebyshev gap between two footprints (0 if they overlap, 1 if adjacent)."""
    FA, FB = footprint(A), footprint(B)
    if FA & FB:
        return 0
    best = 99
    for (i, j) in FA:
        for (k, l) in FB:
            d = max(abs(i - k), abs(j - l))
            if d < best:
                best = d
                if best == 1:
                    return 1
    return best


def centroid(hw):
    h, w, x, y, z = hw
    return (x + (h - 1) / 2.0, y + (w - 1) / 2.0, z)


def centroid_dist(A, B):
    a, b = centroid(A), centroid(B)
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5


# ------------------------------------------------------- independent replay
def replay_occs(log):
    """Yield (index, occ_before) for every log entry, rebuilding occ from accepted bricks."""
    occ = set()
    for i, e in enumerate(log):
        yield i, occ
        if e["res"] == "ok":
            hw = parse(e["cand"])
            if hw is None:
                raise ValueError(f"accepted but unparseable: {e}")
            occ = occ | cells_of(hw)


def recheck(cand, occ, support=True):
    """Verdict of `cand` against `occ`, via the engine's own local_check."""
    err, _ = local_check(cand, occ, support)
    return err or "ok"


def support_status(hw, occ):
    """grounded / under / none for a parsed candidate against occ."""
    h, w, x, y, z = hw
    if z == 0:
        return "ground"
    F = footprint(hw)
    if any((i, j, z - 1) in occ for (i, j) in F):
        return "under"
    return "none"


# ------------------------------------------------ fast feasibility counter
def p_ok(occ):
    """Fraction of ALL legal placements that would pass local_check(support=True).

    Returns (p_ok, n_ok, n_total, p_free).  Pure-python prefix sums over the 20x20 grid.
    """
    pref = {}
    stacked = {}
    for (i, j, z) in occ:
        stacked.setdefault(z, []).append((i, j))
    for z, pts in stacked.items():
        g = [[0] * (G + 1) for _ in range(G + 1)]
        for (i, j) in pts:
            g[i + 1][j + 1] = 1
        for i in range(G):
            row = g[i + 1]
            up = g[i]
            for j in range(G):
                row[j + 1] += up[j + 1] + row[j] - up[j]
        pref[z] = g

    def rect(g, x, y, h, w):
        return g[x + h][y + w] - g[x][y + w] - g[x + h][y] + g[x][y]

    zero = [[0] * (G + 1) for _ in range(G + 1)]
    n_ok = n_total = n_free = 0
    for (h, w) in DIMS:
        for z in range(N_Z):
            gz = pref.get(z, zero)
            gb = pref.get(z - 1, zero) if z > 0 else None
            for x in range(G - h + 1):
                for y in range(G - w + 1):
                    n_total += 1
                    if rect(gz, x, y, h, w):
                        continue
                    n_free += 1
                    if z > 0 and rect(gb, x, y, h, w) == 0:
                        continue
                    n_ok += 1
    return n_ok / n_total, n_ok, n_total, n_free / n_total


# ---------------------------------------------------------------- episodes
def episodes(log, end, fallback_step, fallback_reason, n_free):
    """Split a log into search episodes (maximal same-step runs of rejections).

    Each episode: dict(step, entries=[log entries], outcome='accept'|'none',
                       end_reason=..., anchor=first entry, accept=the accepted entry|None)
    """
    eps = []
    cur = None
    for i, e in enumerate(log):
        if e["res"] == "ok":
            if cur is not None:
                cur["outcome"] = "accept"
                cur["accept"] = e
                eps.append(cur)
                cur = None
            continue
        if cur is None or cur["step"] != e["step"]:
            if cur is not None:
                cur["outcome"] = "none"
                cur["end_reason"] = "interrupted"
                eps.append(cur)
            cur = {"step": e["step"], "entries": [], "accept": None}
        cur["entries"].append(e)
    if cur is not None:
        cur["outcome"] = "none"
        if fallback_step == cur["step"]:
            cur["end_reason"] = fallback_reason or "fallback"
        elif n_free and fallback_step is not None and fallback_step < cur["step"]:
            cur["end_reason"] = "after_fallback"
        else:
            cur["end_reason"] = end or "unknown"
        eps.append(cur)
    for ep in eps:
        ep.setdefault("end_reason", None)
    return eps


# ---------------------------------------------------------------- classify
def classify(A, B):
    """Mutually exclusive class of the transition A -> B (see PROTOCOL.md §3)."""
    if B is None:
        return "R6_none"
    pa, pb = parse(A), parse(B)
    if pb is None:
        return "R0_unparsed"
    if pa is None:
        return "R0_unparsed"
    if pa == pb:
        return "R1_repeat"
    if (pa[2], pa[3], pa[4]) == (pb[2], pb[3], pb[4]):
        return "R2_resize"
    if (pa[2], pa[3]) == (pb[2], pb[3]) and (pa[0], pa[1]) == (pb[0], pb[1]):
        return "R3_height"
    g = gap_between(pa, pb)
    if g <= 2:
        return "R4_local"
    return "R5_far"


def sha(*parts) -> str:
    return hashlib.sha256("/".join(map(str, parts)).encode()).hexdigest()
