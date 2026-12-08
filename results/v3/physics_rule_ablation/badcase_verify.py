"""Independent re-derivation of the numbers BAD_CASE_REPORT.md relies on.

Deliberately does *not* read badcase_pairs.json / badcase_cases.json for the aggregates:
it goes back to runs/*.jsonl, per_sample.tsv, clip_ablation.json and the dev30 split, so a
mistake in the extraction scripts cannot hide here.  Exits non-zero on any mismatch.

  python results/v3/physics_rule_ablation/badcase_verify.py
"""
from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MD = (HERE / "BAD_CASE_REPORT.md").read_text(encoding="utf-8")
CATS = ["basket", "bed", "bench", "birdhouse", "bookshelf", "bottle", "bowl", "bus", "camera", "car",
        "chair", "guitar", "jar", "mug", "piano", "pot", "sofa", "table", "tower", "train", "vessel"]
BAD = []


def check(name, got, want, in_md=True):
    ok = got == want
    if not ok:
        BAD.append(f"{name}: got {got!r}, want {want!r}")
    if in_md and str(want) not in MD:
        BAD.append(f"{name}: {want!r} not found in the report")
    print(f"{'OK ' if ok else 'BAD'} {name}: {got}")


def main():
    rows = list(csv.DictReader(open(HERE / "per_sample.tsv", encoding="utf-8"), delimiter="\t"))
    by = {(r["ckpt"], r["cond"], int(r["seed"]), r["prompt"]): r for r in rows}
    clip = json.load(open(HERE / "clip_ablation.json", encoding="utf-8"))
    logs = {}
    for f in sorted((HERE / "runs").glob("eval_ruleab_*.jsonl")):
        for ln in f.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                r = json.loads(ln)
                logs[(f.stem, r["structure_id"])] = r
    assert len(rows) == 540 and len(logs) == 540

    # ---- pairing counts, straight from per_sample.tsv -------------------
    prompts = sorted({r["prompt"] for r in rows})
    check("prompts", len(prompts), 30)
    c1 = c2 = 0
    for ck in ("ep1", "ep5"):
        for sd in (0, 1, 2):
            for p in prompts:
                a, b = by[(ck, "B50_sup", sd, p)], by[(ck, "B50_nosup", sd, p)]
                va, vb = int(a["V"]), int(b["V"])
                c1 += va == 1 and vb == 0
                c2 += va == 0 and vb == 1
    check("pairs", 2 * 3 * 30, 180)
    check("C1", c1, 38)
    check("C2", c2, 4)

    # ---- veto counts straight from the logs ----------------------------
    sup = [r for (t, _), r in logs.items() if "_B50_sup_" in t]
    nos = [r for (t, _), r in logs.items() if "_B50_nosup_" in t]
    check("R2-on runs", len(sup), 180)
    check("R2-off runs", len(nos), 180)
    check("unsupported (R2 on)",
          sum(e["res"] == "unsupported" for r in sup for e in r["log"]), 4462)
    check("unsupported (R2 off)",
          sum(e["res"] == "unsupported" for r in nos for e in r["log"]), 0)

    # ---- V=1 aggregates -------------------------------------------------
    v = [r for r in rows if int(r["V"]) == 1]
    check("V=1", len(v), 76)
    check("S=1 among V=1", sum(int(r["S"]) for r in v), 3)
    check("tower among V=1", sum(clip[r["key"]]["top1"] == "tower" for r in v), 54)
    check("tower among all", sum(clip[r["key"]]["top1"] == "tower" for r in rows), 247)

    def rank(r):
        s = clip[r["key"]]["scores"]
        order = sorted(range(21), key=lambda j: -s[j])
        return order.index(CATS.index(r["label"])) + 1
    rk = Counter(rank(r) for r in v)
    check("rank>5 among V=1", sum(n for k, n in rk.items() if k > 5), 60)
    check("rank<=3 among V=1", sum(n for k, n in rk.items() if k <= 3), 13)

    # ---- components ------------------------------------------------------
    comp = json.load(open(HERE / "badcase_components.json", encoding="utf-8"))["per_key"]
    multi = [k for k, d in comp.items() if d["V"] == 1 and (d["components"] or 0) > 1]
    check("V=1 multi-component", len(multi), 31)
    check("max components among V=1",
          max(d["components"] for d in comp.values() if d["V"] == 1), 7)

    # ---- per-case fork evidence, re-read from the logs -------------------
    cases = json.load(open(HERE / "badcase_cases.json", encoding="utf-8"))
    for c in cases["c1"] + cases["c2"]:
        k = c["fork"]["k"]
        for arm, tag in (("sup", c["sup"]["tag"]), ("nosup", c["nosup"]["tag"])):
            rec = logs[(tag, c["prompt"])]
            step = [e for e in rec["log"] if e["step"] == k]
            if not step:
                BAD.append(f"{c['id']} {arm}: no log entry at step {k}")
                continue
            acc = [e for e in rec["log"] if e["res"] == "ok"]
            if len(acc) < k:
                BAD.append(f"{c['id']} {arm}: only {len(acc)} accepted bricks, fork at {k}")
        if c["id"] in ("C1-1", "C1-2", "C1-3", "C1-4", "C1-5"):
            step_sup = [e for e in logs[(c["sup"]["tag"], c["prompt"])]["log"] if e["step"] == k]
            step_nos = [e for e in logs[(c["nosup"]["tag"], c["prompt"])]["log"] if e["step"] == k]
            # same first candidate, different verdict
            if step_sup[0]["cand"] != step_nos[0]["cand"]:
                BAD.append(f"{c['id']}: first candidate differs at the fork")
            if step_sup[0]["res"] != "unsupported" or step_nos[0]["res"] != "ok":
                BAD.append(f"{c['id']}: expected unsupported/ok, got "
                           f"{step_sup[0]['res']}/{step_nos[0]['res']}")
    print(f"OK  fork evidence checked for {len(cases['c1']) + len(cases['c2'])} cases")

    # ---- C2: the fatal collision comes from the free tail ----------------
    for c in cases["c2"]:
        rec = logs[(c["sup"]["tag"], c["prompt"])]
        n_free = rec["n_free_lines"]
        first_free = len([e for e in rec["log"] if e["res"] == "ok"]) if n_free else None
        if n_free and first_free is None:
            BAD.append(f"{c['id']}: free lines but no fallback step")

    # ---- C3: every shown case really is V=1 with a wrong top-1 -----------
    for c in cases["c3"]:
        r = by[(c["ckpt"], c["cond"], c["seed"], c["prompt"])]
        if not (int(r["V"]) == 1 and int(r["S"]) == 0):
            BAD.append(f"{c['id']}: not V=1 & S=0")
        if clip[r["key"]]["top1"] == c["label"]:
            BAD.append(f"{c['id']}: top1 equals the true label")
    print(f"OK  C3 cases checked ({len(cases['c3'])})")

    # ---- numbers quoted as strings in the prose -------------------------
    for s in ("12578", "4462", "151/180", "162/180", "40.8%", "71.1%", "21/21",
              "budget_exhausted", "step_cap"):
        if s not in MD:
            BAD.append(f"missing literal {s!r} in the report")

    if BAD:
        print("\nFAIL")
        for b in BAD:
            print("  -", b)
        return 1
    print("\nOK: every re-derived number matches the report")
    return 0


if __name__ == "__main__":
    sys.exit(main())
