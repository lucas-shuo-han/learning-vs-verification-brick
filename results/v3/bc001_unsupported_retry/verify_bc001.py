"""BC-001 independent verification.

Deliberately does NOT import bc001_lib and does NOT read any intermediate table
(audit.json / retry_analysis.json / the TSVs). Everything is recomputed from runs/ and
per_sample.tsv with a second, independent implementation of the geometry, and the
engine's local_check is re-derived rather than called.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RUNS = ROOT / "results" / "v3" / "physics_rule_ablation" / "runs"
PER = ROOT / "results" / "v3" / "physics_rule_ablation" / "per_sample.tsv"

DIMS = {(2, 4), (4, 2), (2, 6), (6, 2), (1, 2), (2, 1), (1, 4), (4, 1), (1, 6), (6, 1), (1, 8), (8, 1), (1, 1), (2, 2)}
G = 20
PAT = re.compile(r"([0-9]+)x([0-9]+) \(([0-9]+),([0-9]+),([0-9]+)\)")

fails = []


def check(name, got, want):
    ok = got == want
    print(f"{'PASS' if ok else 'FAIL'}  {name}: got={got!r} want={want!r}")
    if not ok:
        fails.append(name)


def chk(line, occ, support):
    """Independent local_check."""
    m = PAT.fullmatch(line.strip())
    if not m:
        return "format", None
    h, w, x, y, z = [int(v) for v in m.groups()]
    if (h, w) not in DIMS:
        return "dims", None
    if x < 0 or y < 0 or x + h > G or y + w > G or not (0 <= z < G):
        return "out_of_bounds", None
    cells = set()
    for i in range(x, x + h):
        for j in range(y, y + w):
            if (i, j, z) in occ:
                return "collision", None
            cells.add((i, j, z))
    if support and z != 0:
        hit = False
        for (i, j, zz) in cells:
            if (i, j, zz - 1) in occ:
                hit = True
                break
        if not hit:
            return "unsupported", None
    return None, cells


# ---------------------------------------------------------------- load
rows = []
for p in sorted(RUNS.glob("eval_ruleab_*.jsonl")):
    parts = p.stem.replace("eval_ruleab_", "").split("_")
    ck, cond, sd = parts[0], "_".join(parts[1:-1]), parts[-1].lstrip("s")
    for ln in open(p, encoding="utf-8"):
        if ln.strip():
            r = json.loads(ln)
            rows.append((ck, cond, sd, r))

check("n_rows", len(rows), 540)

lab = {}
V = {}
with open(PER, encoding="utf-8") as f:
    for d in csv.DictReader(f, delimiter="\t"):
        lab[d["prompt"]] = d["label"]
        V[(d["key"].split("|")[0].replace("eval_ruleab_", ""), d["prompt"])] = d["V"]

# ---------------------------------------------------------------- totals + 3-way verdict agreement
verdict = Counter()
agree = disagree = 0
for ck, cond, sd, r in rows:
    sup = "nosup" not in cond
    occ = set()
    for e in r["log"]:
        if e["res"] != "eos":
            err, cells = chk(e["cand"], occ, sup)
            verdict[err or "ok"] += 1
            if (err or "ok") != e["res"]:
                disagree += 1
            else:
                agree += 1
        if e["res"] == "ok":
            _, cells = chk(e["cand"], occ, sup)
            occ = occ | cells
check("independent_replay_agree", agree, 54905)
check("independent_replay_disagree", disagree, 0)
check("n_unsupported", verdict["unsupported"], 4462)
check("n_collision", verdict["collision"], 4921)
check("n_ok", verdict["ok"], 45150)
check("n_oob", verdict["out_of_bounds"], 368)
check("n_total", sum(verdict.values()), 54905)

by = Counter()
lab_unsup = Counter()
for ck, cond, sd, r in rows:
    if "nosup" in cond:
        continue
    n = sum(1 for e in r["log"] if e["res"] == "unsupported")
    if n:
        by[(ck, sd)] += n
        lab_unsup[lab[r["structure_id"]]] += n
check("unsup_ep1_s0", by[("ep1", "0")], 694)
check("unsup_ep1_s1", by[("ep1", "1")], 737)
check("unsup_ep1_s2", by[("ep1", "2")], 546)
check("unsup_ep5_s0", by[("ep5", "0")], 905)
check("unsup_ep5_s1", by[("ep5", "1")], 765)
check("unsup_ep5_s2", by[("ep5", "2")], 815)
check("unsup_total_check", sum(by.values()), 4462)
check("label_car", lab_unsup["car"], 1130)
check("label_table", lab_unsup["table"], 588)
check("label_bookshelf", lab_unsup["bookshelf"], 44)

# ---------------------------------------------------------------- classification, 2nd implementation
def rect_gap(a, b):
    """Chebyshev gap between two axis-aligned footprints, via interval separation.

    a, b = (h, w, x, y, z).  Cell-index distance: adjacent footprints -> 1, overlapping -> 0.
    """
    (ha, wa, xa, ya, _), (hb, wb, xb, yb, _) = a, b
    a_hi, a_wi = xa + ha - 1, ya + wa - 1
    b_lo, b_hi = xb, xb + hb - 1
    b_wlo, b_whi = yb, yb + wb - 1
    dx = max(0, b_lo - a_hi, xa - b_hi)
    dy = max(0, b_wlo - a_wi, ya - b_whi)
    return max(dx, dy)


def overlap(a, b):
    return not (a[2] + a[0] <= b[2] or b[2] + b[0] <= a[2] or a[3] + a[1] <= b[3] or b[3] + b[1] <= a[3])


cls = Counter()
repeat_ok = 0
known_bad = known_bad_ok = 0
repair = Counter()
for ck, cond, sd, r in rows:
    log = r["log"]
    for i, e in enumerate(log):
        if e["res"] != "unsupported":
            continue
        nxt = log[i + 1] if i + 1 < len(log) and log[i + 1]["step"] == e["step"] else None
        if nxt is None:
            cls["R6_none"] += 1
            continue
        pa, pb = PAT.fullmatch(e["cand"]), PAT.fullmatch(nxt["cand"])
        if not (pa and pb):
            cls["R0_unparsed"] += 1
            continue
        A = tuple(int(v) for v in pa.groups())
        B = tuple(int(v) for v in pb.groups())
        if A == B:
            c = "R1_repeat"
            if nxt["res"] == "unsupported":
                repeat_ok += 1
        elif A[2:5] == B[2:5]:
            c = "R2_resize"
        elif A[2] == B[2] and A[3] == B[3] and A[0] == B[0] and A[1] == B[1]:
            c = "R3_height"
        elif overlap(A, B) or rect_gap(A, B) <= 2:
            c = "R4_local"
        else:
            c = "R5_far"
        cls[c] += 1
        if B[4] == 0:
            repair["ground"] += 1
        prev = [x["cand"] for x in log[:i + 1] if x["step"] == e["step"]]
        if nxt["cand"] in prev:
            known_bad += 1
            if nxt["res"] == "ok":
                known_bad_ok += 1

check("cls_R1", cls["R1_repeat"], 1780)
check("cls_R4", cls["R4_local"], 1558)
check("cls_R5", cls["R5_far"], 837)
check("cls_R2", cls["R2_resize"], 193)
check("cls_R3", cls["R3_height"], 0)
check("cls_R6", cls["R6_none"], 94)
check("cls_total", sum(cls.values()), 4462)
check("repeat_all_unsupported", repeat_ok, 1780)
check("known_bad", known_bad, 2780)
check("known_bad_never_ok", known_bad_ok, 0)
check("next_is_ground", repair["ground"], 11)

# ---------------------------------------------------------------- episodes
n_ep = n_acc = 0
unsup_ep = unsup_acc = 0
for ck, cond, sd, r in rows:
    eps = []          # list of (entries, resolved)
    cur = []
    for e in r["log"]:
        if e["res"] == "ok":
            if cur:
                eps.append((cur, True))
                cur = []
            continue
        if cur and cur[0]["step"] != e["step"]:
            eps.append((cur, False))
            cur = []
        cur.append(e)
    if cur:
        eps.append((cur, False))
    n_ep += len(eps)
    n_acc += sum(1 for _, a in eps if a)
    for entries, a in eps:
        if any(e["res"] == "unsupported" for e in entries):
            unsup_ep += 1
            unsup_acc += 1 if a else 0
check("n_episodes", n_ep, 2455)
check("n_episodes_resolved", n_acc, 2280)
check("n_unsup_episodes", unsup_ep, 815)
check("n_unsup_episodes_resolved", unsup_acc, 711)

# ---------------------------------------------------------------- p_ok brute force on a sample
feas = json.load(open(HERE / "feasibility_cache.json", encoding="utf-8"))
keys = sorted(feas)[:: max(1, len(feas) // 8)][:8]
states = {}
rows_by_tag = {(ck + "_" + cond + "_s" + sd, r["idx"]): r for ck, cond, sd, r in rows}
for k in keys:
    tag, idx, st = k.rsplit("|", 2)
    r = rows_by_tag[(tag, int(idx))]
    sup = "nosup" not in tag          # replay the accepted prefix under the arm's own rule
    acc = [e["cand"] for e in r["log"] if e["res"] == "ok"][: int(st)]
    o = set()
    for c in acc:
        _, cells = chk(c, o, sup)
        o |= cells
    states[k] = o

bad = 0
for st, occ in states.items():
    tot = ok = free = 0
    for (h, w) in DIMS:
        for z in range(G):
            for x in range(G - h + 1):
                for y in range(G - w + 1):
                    tot += 1
                    if any((i, j, z) in occ for i in range(x, x + h) for j in range(y, y + w)):
                        continue
                    free += 1
                    if z == 0 or any((i, j, z - 1) in occ for i in range(x, x + h) for j in range(y, y + w)):
                        ok += 1
    got = feas[st]
    if got["n_ok"] != ok or abs(got["p_ok"] - ok / tot) > 1e-9 or abs(got["p_free"] - free / tot) > 1e-9:
        bad += 1
check("p_ok_bruteforce_states_checked", len(states), 8)
check("p_ok_bruteforce_mismatch", bad, 0)

# ---------------------------------------------------------------- fallback replay
sup_free = sup_bad = 0
for ck, cond, sd, r in rows:
    if "nosup" in cond or "sup" not in cond:
        continue
    raw = [l for l in r["attempts"][0]["raw"].split("\n") if l.strip()]
    acc = [e["cand"] for e in r["log"] if e["res"] == "ok"]
    assert raw[:len(acc)] == acc
    free = raw[len(acc):]
    sup_free += len(free)
    occ = set()
    for c in acc:
        _, cells = chk(c, occ, True)
        occ |= cells
    for ln in free:
        err, cells = chk(ln, occ, True)
        if err:
            sup_bad += 1
        if cells:
            occ |= cells
check("fallback_free_lines_R2_on", sup_free, 23476)

# ---------------------------------------------------------------- deliverables
for f in ["unsupported_events.tsv", "retry_episodes.tsv", "retry_analysis.json", "audit.json",
          "fallback_check.json", "training_signals.tsv", "training_signals_summary.json",
          "feasibility_cache.json", "PROTOCOL.md", "BC001_REPORT.md"]:
    check(f"exists_{f}", (HERE / f).exists(), True)
for i in range(6):
    pass
figs = sorted(HERE.glob("fig_*.png"))
check("n_figures", len(figs), 6)

with open(HERE / "unsupported_events.tsv", encoding="utf-8") as f:
    n = sum(1 for _ in f) - 1
check("events_tsv_rows", n, 4462)
with open(HERE / "retry_episodes.tsv", encoding="utf-8") as f:
    n = sum(1 for _ in f) - 1
check("episodes_tsv_rows", n, 2455)
with open(HERE / "training_signals.tsv", encoding="utf-8") as f:
    n = sum(1 for _ in f) - 1
check("signals_tsv_rows", n, 12035)

# report must quote the headline numbers
txt = (HERE / "BC001_REPORT.md").read_text(encoding="utf-8")
for s in ["4462", "1780", "39.89%", "2780", "62.3%", "813", "41.9%", "0.053", "23476",
          "48", "77", "815", "711", "104", "9018", "5812", "737"]:
    check(f"report_contains_{s}", s in txt, True)
check("no_literal_None_in_prose", re.search(r"\bNone\b", re.sub(r"```.*?```", "", txt, flags=re.S)) is not None, False)

print()
print("FAILURES:", fails if fails else "none")
sys.exit(1 if fails else 0)
