"""BC-002 independent verification.

Recomputes, with a second implementation and without trusting the intermediate tables:
  * the 355 fallback boundaries and their 5 assertions,
  * every per-brick fallback verdict (64157) and the FIB of every structure,
  * the first_bad_index-in-suffix attribution,
  * the "first fallback brick == a just-rejected candidate" count,
  * the four-way transition counts (from the raw solver outputs), re-solving a sample of A and S.
"""
from __future__ import annotations

import csv
import json
import re
import statistics as st
import sys
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RUNS = ROOT / "results" / "v3" / "physics_rule_ablation" / "runs"
ABL = RUNS.parent

DIMS = {(2, 4), (4, 2), (2, 6), (6, 2), (1, 2), (2, 1), (1, 4), (4, 1), (1, 6), (6, 1), (1, 8), (8, 1), (1, 1), (2, 2)}
PAT = re.compile(r"([0-9]+)x([0-9]+) \(([0-9]+),([0-9]+),([0-9]+)\)")
fails = []
sys.path.insert(0, str(ROOT))          # needed in spawned workers for `import brickexp`


def check(name, got, want):
    ok = got == want
    print(f"{'PASS' if ok else 'FAIL'}  {name}: got={got!r} want={want!r}")
    if not ok:
        fails.append(name)


# ---------------------------------------------------------------- independent checker
def verdict(line, occ, support=True):
    """-> (kind, cells). cells is the brick's voxel set whenever the brick is parseable,
    dimensionally valid and in grid (matches the accumulation convention of the TSV)."""
    m = PAT.fullmatch(line.strip())
    if not m:
        return "format", None
    h, w, x, y, z = [int(v) for v in m.groups()]
    if (h, w) not in DIMS:
        return "dims", None
    if x < 0 or y < 0 or x + h > 20 or y + w > 20 or not (0 <= z < 20):
        return "out_of_bounds", None
    cells = {(i, j, z) for i in range(x, x + h) for j in range(y, y + w)}
    if cells & occ:
        return "collision", cells
    if support and z != 0 and not any((i, j, z - 1) in occ for (i, j, _) in cells):
        return "unsupported", cells
    return "ok", cells


def load_rows():
    rows = []
    for p in sorted(RUNS.glob("eval_ruleab_*.jsonl")):
        tag = p.stem.replace("eval_ruleab_", "")
        for ln in open(p, encoding="utf-8"):
            if ln.strip():
                rows.append((tag, json.loads(ln)))
    return rows


rows = load_rows()
check("n_rows", len(rows), 540)

# ---------------------------------------------------------------- boundaries + per-brick
asserts = Counter()
n_struct = n_suf = 0
viol = Counter()
fib = {}
first_same = Counter()
first_bad_in_suffix = Counter()
pre_ok_len = {}
for tag, r in rows:
    if not r["n_free_lines"]:
        continue
    raw = [l for l in r["attempts"][0]["raw"].split("\n") if l.strip()]
    pre = [e["cand"] for e in r["log"] if e["res"] == "ok"]
    suf = raw[len(pre):]
    asserts["p1"] += raw[:len(pre)] == pre
    asserts["p2"] += len(suf) == r["n_free_lines"]
    asserts["p3"] += "\n".join(pre + suf) == r["attempts"][0]["raw"]
    asserts["p4"] += len(pre) == sum(1 for e in r["log"] if e["res"] == "ok")
    asserts["p5"] += r["fallback_step"] == len(pre)
    n_struct += 1
    n_suf += len(suf)
    pre_ok_len[(tag, r["idx"])] = len(pre)

    occ = set()
    for c in pre:
        k, cells = verdict(c, occ)
        if cells:
            occ |= cells
    f = None
    for k, c in enumerate(suf):
        kind, cells = verdict(c, occ)
        if kind != "ok":
            viol[kind] += 1
            if f is None:
                f = k
        if cells:
            occ |= cells
    if f is not None:
        fib[(tag, r["idx"])] = f

    # first fallback brick vs the candidates rejected in the last step
    if pre and suf:
        last = [e["cand"] for e in r["log"] if e["res"] != "ok" and e["step"] == r["fallback_step"]]
        first_same["identical" if suf[0] in last else "other"] += 1

check("n_fallback_structures", n_struct, 355)
check("n_suffix_bricks", n_suf, 64157)
for k in ("p1", "p2", "p3", "p4", "p5"):
    check(f"assert_{k}", asserts[k], 355)

A = json.load(open(HERE / "fallback_audit.json", encoding="utf-8"))
BS = json.load(open(HERE / "brick_summary.json", encoding="utf-8"))
check("format_bricks", viol["format"], BS["viol"]["format"])
# the TSV's flag columns mark unparseable bricks as dims_ok=0 AND in_bounds=0, so the summary
# counts them under both keys; compare on that convention.
check("dims_or_unparsed", viol["dims"] + viol["format"], BS["viol"]["dims"])
check("collision_bricks", viol["collision"], BS["viol"]["collides_bricks"])
check("unsupported_bricks", viol["unsupported"], BS["viol"]["unsupported_bricks"])
# the TSV marks in_bounds=0 for unparseable bricks too, so the summary counts them together
check("oob_or_unparsed", viol["out_of_bounds"] + viol["format"], BS["viol"]["out_of_bounds"])
check("total_illegal", sum(viol[k] for k in ("format", "dims", "out_of_bounds", "collision", "unsupported")),
      BS["viol"]["illegal"])
check("struct_with_fib", len(fib), A["T4_fib"]["main"]["with_fib"] + A["T4_fib"]["B0"]["with_fib"])
check("fib_at_k0_main", sum(1 for (t, i), v in fib.items() if v == 0 and pre_ok_len[(t, i)] > 0),
      A["T4_fib"]["main"]["fib_at_k0"])
check("first_suffix_identical", first_same["identical"], 149)

# ---------------------------------------------------------------- attribution
frozen = json.load(open(ABL / "gurobi_ablation.json", encoding="utf-8"))
in_suf = in_pre = nok = 0
for tag, r in rows:
    if not r["n_free_lines"] or pre_ok_len[(tag, r["idx"])] == 0:
        continue
    key = f"eval_ruleab_{tag}|{r['structure_id']}"
    b = frozen[key]
    if b["ok"]:
        nok += 1
    elif b.get("first_bad_index") is None:
        in_pre += 0      # cannot happen: a failing check always reports an index or is a format error
        print("   note: failing structure without first_bad_index", key)
    elif b["first_bad_index"] >= pre_ok_len[(tag, r["idx"])]:
        in_suf += 1
    else:
        in_pre += 1
check("first_bad_in_suffix", in_suf, A["T4_attribution"]["first_bad_in_suffix"])
check("first_bad_in_prefix", in_pre, A["T4_attribution"]["first_bad_in_prefix"])
check("B_valid_main", nok, A["T4_attribution"]["B_valid"])

# ---------------------------------------------------------------- four-way from raw solver outputs
pre_g = json.load(open(HERE / "prefix_gurobi.json", encoding="utf-8"))
stop_g = json.load(open(HERE / "stop_gurobi.json", encoding="utf-8"))
c = Counter()
cs = Counter()
for tag, r in rows:
    if not r["n_free_lines"]:
        continue
    key = f"eval_ruleab_{tag}|{r['structure_id']}"
    a_ok = bool(pre_g[key]["ok"]) and pre_ok_len[(tag, r["idx"])] > 0
    b_ok = bool(frozen[key]["ok"])
    s_ok = bool(stop_g[key]["ok"])
    if pre_ok_len[(tag, r["idx"])] == 0:
        continue
    c[("VV" if a_ok and b_ok else "VI" if a_ok else "IV" if b_ok else "II")] += 1
    cs[("VV" if s_ok and b_ok else "VI" if s_ok else "IV" if b_ok else "II")] += 1
tm = A["T3_frozen_main"]
check("trans_VV", c["VV"], tm["VV"])
check("trans_VI", c["VI"], tm["VI"])
check("trans_IV", c["IV"], tm["IV"])
check("trans_II", c["II"], tm["II"])
check("stop_valid_main", cs["VV"] + cs["VI"], 127)

# ---------------------------------------------------------------- re-solve a sample of A and S
def _work(job):
    key, text = job
    from brickexp.checker import check as gcheck
    r = gcheck(text or "", use_gurobi=True,
               gurobi_kwargs={"threads": 1, "time_limit": 600, "grb_params": {}})
    return key, {"ok": bool(r.ok), "failure": r.failure or "ok"}


def main():
    import hashlib
    cand = []
    for tag, r in rows:
        if not r["n_free_lines"] or pre_ok_len[(tag, r["idx"])] == 0:
            continue
        key = f"eval_ruleab_{tag}|{r['structure_id']}"
        pre = [e["cand"] for e in r["log"] if e["res"] == "ok"]
        cand.append((key, "\n".join(pre), hashlib.sha256(key.encode()).hexdigest()))
    cand.sort(key=lambda x: x[2])
    ok_ones = [x for x in cand if pre_g[x[0]]["ok"]][:10]
    bad_ones = [x for x in cand if not pre_g[x[0]]["ok"]][:10]
    s_ones = [x for x in cand if stop_g[x[0]]["ok"] and not pre_g[x[0]]["ok"]][:6]
    jobs_A = [(k, t) for k, t, _ in ok_ones + bad_ones]
    with Pool(4) as pool:
        res = dict(pool.imap_unordered(_work, jobs_A, chunksize=1))
    bad = [k for k, v in res.items() if v["ok"] != pre_g[k]["ok"]]
    check("resample_A_n", len(res), 20)
    check("resample_A_disagree", len(bad), 0)

    # stop variant: structures whose prefix was invalid but the stop-variant was valid
    jobs_S = []
    for k, t, _ in s_ones:
        tag, sid = k.replace("eval_ruleab_", "").split("|")
        r = next(r for tg, r in rows if tg == tag and r["structure_id"] == sid)
        pre = [e["cand"] for e in r["log"] if e["res"] == "ok"]
        raw = [l for l in r["attempts"][0]["raw"].split("\n") if l.strip()]
        suf = raw[len(pre):]
        f = fib[(tag, r["idx"])]
        jobs_S.append((k, "\n".join(pre + suf[:f])))
    if jobs_S:
        with Pool(4) as pool:
            resS = dict(pool.imap_unordered(_work, jobs_S, chunksize=1))
        badS = [k for k, v in resS.items() if v["ok"] != stop_g[k]["ok"]]
        check("resample_S_n", len(resS), len(jobs_S))
        check("resample_S_disagree", len(badS), 0)

    # ------------------------------------------------------------ deliverables
    for f in ["BC002_REPORT.md", "fallback_transitions.tsv", "fallback_bricks.tsv", "fallback_audit.json",
              "prefix_vs_full.png", "failure_mechanisms.png", "PROTOCOL.md", "boundaries.json",
              "prefix_gurobi.json", "stop_gurobi.json", "full_resolve_check.json", "addendum.json"]:
        check(f"exists_{f}", (HERE / f).exists(), True)

    n = sum(1 for _ in open(HERE / "fallback_transitions.tsv", encoding="utf-8")) - 1
    check("transitions_rows", n, 355)
    n = sum(1 for _ in open(HERE / "fallback_bricks.tsv", encoding="utf-8")) - 1
    check("bricks_rows", n, 64157)

    fr = json.load(open(HERE / "full_resolve_check.json", encoding="utf-8"))
    check("full_resolve_n", fr["n"], 40)
    check("full_resolve_agree", fr["n_agree"], 40)

    txt = (HERE / "BC002_REPORT.md").read_text(encoding="utf-8")
    for s in ["72.57%", "1.14%", "85.1%", "149", "125", "170", "98.27%", "64157", "355", "1775",
              "1001", "96/101", "53/74", "23.36%", "72.25%"]:
        check(f"report_contains_{s}", s in txt, True)
    check("no_None_in_prose", re.search(r"\bNone\b", re.sub(r"```.*?```", "", txt, flags=re.S)) is not None, False)

    print()
    print("FAILURES:", fails if fails else "none")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
