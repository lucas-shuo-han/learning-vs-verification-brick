"""EXP-WO-001 step 3 (CPU): classify proposals, compute M1-M3, paired checkpoint differences, cluster bootstrap.

  python results/exp_wo001/analyze.py --raw RAW_DIR --manifest results/exp_wo001/manifest/prefixes_main.jsonl \
         --out results/exp_wo001/analysis --ref 237 --cmp 1185 [--ckpts 237 474 711 948 1185]

Classes (mutually exclusive, every proposal gets exactly one; codes from brickexp.brick_reject.local_check):
  eos        empty text and generation ended by EOS (not by the "\\n" stop string)
  syntax     truncated (24-token cap), empty line, format, dims
  bounds     out_of_bounds
  collision  collision
  support    unsupported (passes R1, fails R2 only)
  compatible passes local_check(support=True)
Every metric is a pooled ratio sum(num)/sum(den) over prefixes; prefix-mean metrics have den=1 per prefix.
CIs: percentile bootstrap, B=2000, resampling structures (clusters) with replacement, seed 0.
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from brickexp.brick_reject import local_check  # noqa: E402

LINE = re.compile(r"(\d+)x(\d+) \((\d+),(\d+),(\d+)\)")
CLASSES = ["syntax", "bounds", "collision", "support", "compatible", "eos"]
KS = [1, 4, 8, 32]


def occ_of(prefix):
    occ = set()
    for b in prefix:
        err, cells = local_check(b, occ, False)
        if err:
            raise ValueError(f"gold prefix brick fails R1: {b} {err}")
        occ |= cells
    return occ


def classify(p, occ):
    text = p["text"].strip()
    eos = p["finish"] == "stop" and p.get("stop_reason") is None
    if not text and eos:
        return "eos", "eos"
    if p["finish"] == "length":
        return "syntax", "truncated"
    if not text:
        return "syntax", "empty_line"
    err, _ = local_check(text, occ, True)
    return {None: ("compatible", "ok"), "format": ("syntax", "format"), "dims": ("syntax", "dims"),
            "out_of_bounds": ("bounds", "out_of_bounds"), "collision": ("collision", "collision"),
            "unsupported": ("support", "unsupported")}[err]


def pass_at_k(n, c, k):
    if k > n:
        return float("nan")
    if n - c < k:
        return 1.0
    return 1.0 - math.comb(n - c, k) / math.comb(n, k)


def prefix_metrics(row, nll, samp):
    """dict metric -> (num, den) for one prefix x checkpoint; None entries are missing."""
    m = {}
    if nll is not None:
        m["nll_brick"] = (nll["nll_brick"], 1)
        m["nll_token"] = (nll["nll_token"], 1)
        m["nll_tok_pooled"] = (nll["nll_brick"], nll["n_target_tokens"])
        m["gold_logprob_exp"] = (math.exp(-nll["nll_brick"]), 1)  # p(gold line)
    if samp is not None:
        occ = occ_of(row["prefix"])
        props = samp["proposals"]
        K = len(props)
        cls = [classify(p, occ) for p in props]
        cnt = collections.Counter(c for c, _ in cls)
        for c in CLASSES:
            m["rate_" + c] = (cnt[c] / K, 1)
        m["cond_support_given_R1pass"] = (cnt["support"], cnt["support"] + cnt["compatible"])
        parsed = [p["text"].strip() for p, (c, sub) in zip(props, cls) if sub not in ("eos", "truncated", "empty_line", "format")]
        m["unique_parsed_ratio"] = (len(set(parsed)) / len(parsed), 1) if parsed else (0.0, 0)
        canon = [p["text"].strip() or "<EOS>" for p in props]
        m["mode_prob"] = (collections.Counter(canon).most_common(1)[0][1] / K, 1)
        m["n_unique_compatible"] = (len({p["text"].strip() for p, (c, _) in zip(props, cls) if c == "compatible"}), 1)
        m["gold_hit"] = (sum(t == row["target"] for t in canon) / K, 1)
        for k in KS:
            m[f"pass@{k}"] = (pass_at_k(K, cnt["compatible"], k), 1)
        m["_subcodes"] = collections.Counter(s for _, s in cls)
    return m


METRICS = (["nll_brick", "nll_token", "nll_tok_pooled", "gold_logprob_exp"] + ["rate_" + c for c in CLASSES]
           + ["cond_support_given_R1pass", "unique_parsed_ratio", "mode_prob", "n_unique_compatible", "gold_hit"]
           + [f"pass@{k}" for k in KS])


def load_jsonl(p):
    return {r["prefix_id"]: r for r in (json.loads(l) for l in open(p, encoding="utf-8") if l.strip())} if p.is_file() else {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True); ap.add_argument("--manifest", required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--ref", default="237"); ap.add_argument("--cmp", default="1185")
    ap.add_argument("--ckpts", nargs="*", default=None); ap.add_argument("--B", type=int, default=2000)
    a = ap.parse_args()
    raw, od = Path(a.raw), Path(a.out); od.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(l) for l in open(a.manifest, encoding="utf-8") if l.strip()]
    ckpts = a.ckpts or [a.ref, a.cmp]
    structs = sorted({r["structure_id"] for r in rows}); sidx = {s: i for i, s in enumerate(structs)}
    per = {}  # (ck, pid) -> metrics
    missing = collections.Counter(); sub = {ck: collections.Counter() for ck in ckpts}
    tsv = []
    for ck in ckpts:
        N, S = load_jsonl(raw / f"nll_{ck}.jsonl"), load_jsonl(raw / f"sample_{ck}.jsonl")
        for r in rows:
            n, s = N.get(r["prefix_id"]), S.get(r["prefix_id"])
            missing[(ck, "nll")] += n is None; missing[(ck, "sample")] += s is None
            m = prefix_metrics(r, n, s)
            if "_subcodes" in m:
                sub[ck].update(m.pop("_subcodes"))
            per[(ck, r["prefix_id"])] = m
            tsv.append([ck, r["prefix_id"], r["structure_id"], r["category_id"], r["type"], r["pos"], r["z"], r["n_bricks"]]
                       + [("%.6g" % (m[k][0] / m[k][1]) if k in m and m[k][1] else "") for k in METRICS])
    with open(od / "per_prefix.tsv", "w", encoding="utf-8") as f:
        f.write("\t".join(["ckpt", "prefix_id", "structure_id", "category_id", "type", "pos", "z", "n_bricks"] + METRICS) + "\n")
        for t in tsv:
            f.write("\t".join(map(str, t)) + "\n")

    # per-structure sums: arrays [n_struct] of num/den for (ck, type, metric); paired versions use intersection
    rng = np.random.default_rng(0)
    W = rng.multinomial(len(structs), [1 / len(structs)] * len(structs), size=a.B).astype(float)  # B x S

    def sums(ck, typ, met, pids):
        num, den = np.zeros(len(structs)), np.zeros(len(structs))
        for r in rows:
            if r["type"] != typ or r["prefix_id"] not in pids:
                continue
            m = per[(ck, r["prefix_id"])]
            if met in m and m[met][1] and not (isinstance(m[met][0], float) and math.isnan(m[met][0])):
                num[sidx[r["structure_id"]]] += m[met][0]; den[sidx[r["structure_id"]]] += m[met][1]
        return num, den

    def est(num, den):
        point = num.sum() / den.sum() if den.sum() else float("nan")
        with np.errstate(invalid="ignore", divide="ignore"):
            bs = (W @ num) / (W @ den)
        return point, bs

    def ci(bs):
        bs = bs[~np.isnan(bs)]
        return [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))] if len(bs) else [None, None]

    def has(ck, pid, met):
        m = per[(ck, pid)]
        return met in m and m[met][1] > 0

    res = {"levels": {}, "paired": {}, "did": {}, "n": {}, "missing": {f"{k[0]}:{k[1]}": v for k, v in missing.items()},
           "subcodes": {ck: dict(v) for ck, v in sub.items()}, "B": a.B, "n_structures": len(structs)}
    allp = {r["prefix_id"] for r in rows}
    for ck in ckpts:
        for typ in "AB":
            for met in METRICS:
                pids = {p for p in allp if has(ck, p, met)}
                num, den = sums(ck, typ, met, pids)
                pt, bs = est(num, den)
                res["levels"][f"{ck}|{typ}|{met}"] = {"est": pt, "ci": ci(bs), "n_prefix": int(sum(1 for r in rows if r["type"] == typ and r["prefix_id"] in pids))}
    for ck in [c for c in ckpts if c != a.ref]:
        for met in METRICS:
            pids = {p for p in allp if has(a.ref, p, met) and has(ck, p, met)}  # paired: both checkpoints present
            bsd = {}
            for typ in "AB":
                n1, d1 = sums(a.ref, typ, met, pids); n2, d2 = sums(ck, typ, met, pids)
                p1, b1 = est(n1, d1); p2, b2 = est(n2, d2)
                bsd[typ] = (p2 - p1, b2 - b1)
                res["paired"][f"{ck}-{a.ref}|{typ}|{met}"] = {"est": p2 - p1, "ci": ci(b2 - b1),
                                                               "n_prefix": int(sum(1 for r in rows if r["type"] == typ and r["prefix_id"] in pids))}
            d = bsd["B"][0] - bsd["A"][0]; db = bsd["B"][1] - bsd["A"][1]
            res["did"][f"{ck}-{a.ref}|B-A|{met}"] = {"est": d, "ci": ci(db)}
    (od / "metrics.json").write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")
    write_table(res, a, ckpts, od)
    try:
        figure(res, a, od)
    except Exception as e:  # figure must not block numbers
        print("figure failed:", e)
    print("wrote", od)


def fmt(x, ci_=None, pct=False):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "n/a"
    f = (lambda v: f"{100 * v:.1f}") if pct else (lambda v: f"{v:.3f}")
    s = f(x)
    if ci_ and ci_[0] is not None:
        s += f" [{f(ci_[0])}, {f(ci_[1])}]"
    return s


PCT = {m for m in METRICS if m.startswith(("rate_", "pass@", "cond_", "gold_", "mode_", "unique_"))}


def write_table(res, a, ckpts, od):
    L = [f"# EXP-WO-001 main table (ref={a.ref}, cmp={a.cmp})", "",
         f"Structures (clusters): {res['n_structures']}; bootstrap B={res['B']}; percentages for rates. "
         "Paired = same prefixes present for both checkpoints. DiD = (cmp-ref on Type B) - (cmp-ref on Type A).", "",
         "| metric | type | ref | cmp | cmp - ref [95% CI] | n | DiD B-A [95% CI] |", "|---|---|---|---|---|---|---|"]
    for met in METRICS:
        pct = met in PCT
        for typ in "AB":
            l1 = res["levels"][f"{a.ref}|{typ}|{met}"]; l2 = res["levels"][f"{a.cmp}|{typ}|{met}"]
            p = res["paired"][f"{a.cmp}-{a.ref}|{typ}|{met}"]
            did = res["did"][f"{a.cmp}-{a.ref}|B-A|{met}"] if typ == "B" else None
            L.append(f"| {met} | {typ} | {fmt(l1['est'], pct=pct)} | {fmt(l2['est'], pct=pct)} | "
                     f"{fmt(p['est'], p['ci'], pct)} | {p['n_prefix']} | {fmt(did['est'], did['ci'], pct) if did else ''} |")
    if len(ckpts) > 2:
        L += ["", "## Trend across checkpoints (levels)", "", "| metric | type | " + " | ".join(ckpts) + " |",
              "|---|---|" + "---|" * len(ckpts)]
        for met in ["nll_brick", "rate_support", "rate_compatible", "mode_prob", "pass@8"]:
            for typ in "AB":
                L.append(f"| {met} | {typ} | " + " | ".join(fmt(res["levels"][f"{c}|{typ}|{met}"]["est"], pct=met in PCT) for c in ckpts) + " |")
    L += ["", "Missing records: " + json.dumps(res["missing"]), "", "Proposal subcodes: " + json.dumps(res["subcodes"])]
    (od / "main_table.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def figure(res, a, od):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(13, 3.8))
    col = {"A": "#4477aa", "B": "#ee6677"}
    # (a) target learning: paired delta NLL per brick
    for i, typ in enumerate("AB"):
        p = res["paired"][f"{a.cmp}-{a.ref}|{typ}|nll_brick"]
        ax[0].bar(i, p["est"], color=col[typ], yerr=[[p["est"] - p["ci"][0]], [p["ci"][1] - p["est"]]] if p["ci"][0] is not None else None, capsize=4)
    ax[0].set_xticks([0, 1], ["A: compatible\ntarget", "B: conflicting\ntarget"]); ax[0].axhline(0, c="k", lw=.6)
    ax[0].set_ylabel(f"Δ NLL per brick (nats), ckpt {a.cmp}−{a.ref}"); ax[0].set_title("(a) Target learning")
    # (b) proposal compatibility deltas
    mets = ["rate_support", "rate_compatible", "mode_prob"]
    for j, met in enumerate(mets):
        for i, typ in enumerate("AB"):
            p = res["paired"][f"{a.cmp}-{a.ref}|{typ}|{met}"]
            x = j * 3 + i
            ax[1].bar(x, 100 * p["est"], color=col[typ], label=f"Type {typ}" if j == 0 else None,
                      yerr=[[100 * (p["est"] - p["ci"][0])], [100 * (p["ci"][1] - p["est"])]] if p["ci"][0] is not None else None, capsize=3)
    ax[1].set_xticks([0.5, 3.5, 6.5], ["support-\nviolating", "fully\ncompatible", "mode\nprob."]); ax[1].axhline(0, c="k", lw=.6)
    ax[1].set_ylabel("Δ percentage points"); ax[1].set_title("(b) Proposal distribution"); ax[1].legend(fontsize=8)
    # (c) P(>=1 compatible in k draws)
    for typ in "AB":
        for ck, ls in ((a.ref, "--"), (a.cmp, "-")):
            ys = [res["levels"][f"{ck}|{typ}|pass@{k}"] for k in KS]
            ax[2].errorbar(KS, [100 * y["est"] for y in ys], yerr=[[100 * (y["est"] - y["ci"][0]) for y in ys], [100 * (y["ci"][1] - y["est"]) for y in ys]],
                           color=col[typ], ls=ls, marker="o", ms=3, capsize=2, label=f"{typ}, ckpt {ck}")
    ax[2].set_xscale("log", base=2); ax[2].set_xticks(KS, [str(k) for k in KS]); ax[2].set_xlabel("draws k")
    ax[2].set_ylabel("P(≥1 compatible) %"); ax[2].set_title("(c) Availability under budget"); ax[2].legend(fontsize=7)
    fig.tight_layout(); fig.savefig(od / "fig_wo001.png", dpi=200); fig.savefig(od / "fig_wo001.pdf")


if __name__ == "__main__":
    main()
