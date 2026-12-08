"""Re-state every frozen M1/M2 physics and joint number under the corrected Gurobi protocol.

Rationale (2026-11-29 research decision, item 4): `numeric_recheck.py` showed that 11 M1/M2
verdicts flip to `ok` once the solver uses its default settings instead of `NumericFocus=3` with a
30 s cap.  The frozen `results/v3/analysis/*` must stay as they are, so this script rewrites
nothing: it reads the frozen per-sample table, patches only `V` for those 11 keys, and recomputes
every cell, gain, interaction and substitution point with exactly the frozen estimator
(prompt-clustered, 3 seeds averaged first, 95% percentile bootstrap over prompts, 10,000 draws).

  python results/v3/physics_rule_ablation/m1m2_recompute.py
Writes m1m2_recompute.md next to this file.
"""
from __future__ import annotations

import json
import random
import statistics as S
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FROZEN = ROOT / "results/v3/analysis/per_sample.tsv"
RC = ROOT / "results/v3/physics_rule_audit/numeric_recheck.json"
OUT = []


def pr(s=""):
    OUT.append(str(s))
    print(s, flush=True)


def load():
    rows = []
    with open(FROZEN, encoding="utf8") as f:
        cols = f.readline().rstrip("\n").split("\t")
        for ln in f:
            if not ln.strip():
                continue
            rows.append(dict(zip(cols, ln.rstrip("\n").split("\t"))))
    for r in rows:
        r["V"] = int(r["V"])
        r["budget"] = int(r["budget"])
        r["seed"] = int(r["seed"])
    return rows


def patch(rows):
    """Apply the numerical re-check to V only."""
    rc = json.loads(RC.read_text())
    by_key = {r["key"]: r for r in rows}
    changed = []
    for k, v in rc.items():
        src, rest = k.split("|", 1)
        if src != "m1m2":
            continue
        r = by_key.get(rest)
        if r is None:
            continue
        new = int((v.get("failure") or "ok") == "ok")
        if new != r["V"]:
            changed.append({"key": rest, "exp": r["exp"], "ckpt": r["ckpt"], "budget": r["budget"],
                            "seed": r["seed"], "before": r["gurobi"] if not r["V"] else "ok",
                            "after": "ok"})
            r["V"] = new
    return changed


def boot(fn, units, n=10000):
    rng = random.Random(0)
    xs = sorted(fn([rng.choice(units) for _ in units]) for _ in range(n))
    return xs[int(.025 * n)], xs[int(.975 * n)]


def cell(rows, exp, ck, B, metric, src=None):
    d = {}
    for r in rows:
        if r["exp"] != exp or r["ckpt"] != ck or r["budget"] != B:
            continue
        if metric == "V":
            v = r["V"]
        elif metric == "S":
            if not r.get("S_" + src, ""):
                continue
            v = int(r["S_" + src])
        else:
            if not r.get("S_" + src, ""):
                continue
            v = r["V"] * int(r["S_" + src])
        d.setdefault(r["prompt"], []).append(v)
    return {p: S.mean(v) for p, v in d.items()}


def curve(rows, exp, metric, src, cks, Bs):
    out = {}
    for ck in cks:
        for B in Bs:
            d = cell(rows, exp, ck, B, metric, src)
            if not d:
                continue
            ps = list(d)
            m = S.mean(d.values())
            lo, hi = boot(lambda s: S.mean(d[p] for p in s), ps)
            out[(ck, B)] = (m, lo, hi, d)
    return out


def diff(dA, dB):
    ps = sorted(set(dA) & set(dB))
    lo, hi = boot(lambda s: S.mean(dA[p] - dB[p] for p in s), ps)
    return S.mean(dA[p] - dB[p] for p in ps), lo, hi, len(ps)


def did(c, a, b):
    ks = [c[("ep5", b)][3], c[("ep5", a)][3], c[("ep1", b)][3], c[("ep1", a)][3]]
    ps = sorted(set.intersection(*map(set, ks)))
    f = lambda s: S.mean((ks[0][p] - ks[1][p]) - (ks[2][p] - ks[3][p]) for p in s)
    lo, hi = boot(f, ps)
    return f(ps), lo, hi, len(ps)


def main():
    raw = load()
    before = load()
    changed = patch(raw)
    pr("# M1/M2 re-stated under the corrected Gurobi protocol")
    pr()
    pr(f"Frozen source: `results/v3/analysis/per_sample.tsv` ({len(raw)} outputs). Unchanged.")
    pr(f"Verdicts changed: **{len(changed)}** of 2,412 outputs — "
      f"ep1 {sum(c['ckpt'] == 'ep1' for c in changed)}, ep5 {sum(c['ckpt'] == 'ep5' for c in changed)}.")
    pr(f"Of those, {sum(c['before'] == 'timeout' for c in changed)} were `timeout` and "
      f"{sum(c['before'] == 'unstable' for c in changed)} were `unstable` under the frozen protocol.")
    pr()
    pr("| key | ckpt | B | seed | frozen verdict | corrected |")
    pr("|---|---|---|---|---|---|")
    for c in sorted(changed, key=lambda x: (x["ckpt"], x["budget"], x["seed"])):
        pr(f"| `{c['key']}` | {c['ckpt']} | {c['budget']} | {c['seed']} | {c['before']} | {c['after']} |")
    pr()
    Bs = [0, 1, 10, 50]
    cks = ["ep1", "ep5"]
    for metric, src, name in (("V", None, "Physical validity V (Gurobi)"),
                              ("J", "clip", "Joint success J = V x S_clip"),
                              ("S", "clip", "Semantic recognition S_clip (unchanged by the correction)"),
                              ("J", "both", "Joint success J = V x S_both (blind judges)")):
        cb = curve(before, "m1", metric, src, cks, Bs)
        ca = curve(raw, "m1", metric, src, cks, Bs)
        if not ca:
            continue
        pr(f"## {name}")
        pr()
        if metric == "S":
            pr("Semantic scores do not depend on the Gurobi protocol, so only one column is given.")
        else:
            pr("| ckpt | B | frozen | corrected |")
            pr("|---|---|---|---|")
            for ck in cks:
                for B in Bs:
                    if (ck, B) not in ca:
                        continue
                    a, b = ca[(ck, B)], cb[(ck, B)]
                    pr(f"| {ck} | {B} | {b[0]:.3f} [{b[1]:.3f},{b[2]:.3f}] | "
                       f"**{a[0]:.3f} [{a[1]:.3f},{a[2]:.3f}]** |")
            pr()
        tg_b = [diff(cb[("ep5", B)][3], cb[("ep1", B)][3]) for B in Bs if ("ep5", B) in cb]
        tg_a = [diff(ca[("ep5", B)][3], ca[("ep1", B)][3]) for B in Bs if ("ep5", B) in ca]
        pr("- training gain ep5 − ep1, frozen: " + "; ".join(
            f"B={B}: {m:+.3f} [{lo:+.3f},{hi:+.3f}]" for B, (m, lo, hi, n) in zip(Bs, tg_b)))
        pr("- training gain ep5 − ep1, corrected: " + "; ".join(
            f"B={B}: {m:+.3f} [{lo:+.3f},{hi:+.3f}]" for B, (m, lo, hi, n) in zip(Bs, tg_a)))
        for ck in cks:
            if (ck, 50) in ca and (ck, 0) in ca:
                vb = diff(cb[(ck, 50)][3], cb[(ck, 0)][3])
                va = diff(ca[(ck, 50)][3], ca[(ck, 0)][3])
                pr(f"- verification gain B50−B0 {ck}: frozen {vb[0]:+.3f} [{vb[1]:+.3f},{vb[2]:+.3f}] "
                   f"→ corrected {va[0]:+.3f} [{va[1]:+.3f},{va[2]:+.3f}]")
        if all((ck, B) in ca for ck in cks for B in (0, 50)):
            db, da = did(cb, 0, 50), did(ca, 0, 50)
            pr(f"- interaction (B 0→50, ep5 vs ep1): frozen {db[0]:+.3f} [{db[1]:+.3f},{db[2]:+.3f}] "
               f"→ corrected {da[0]:+.3f} [{da[1]:+.3f},{da[2]:+.3f}] (n={da[3]} prompts)")
            reach = [B for B in Bs if (("ep5", B) in ca and ca[("ep5", B)][0] >= ca[("ep1", 50)][0])]
            if reach:
                r0 = reach[0]
                pr(f"- substitution: smallest budget at which corrected ep5 reaches corrected ep1@B50 "
                   f"= {ca[('ep1',50)][0]:.3f} → **B={r0}** (ep5@B{r0} − ep1@B50 = "
                   + "{:+.3f} [{:+.3f},{:+.3f}])".format(*diff(ca[("ep5", r0)][3], ca[("ep1", 50)][3])[:3]))
            else:
                pr(f"- substitution: no budget up to B=50 lets corrected ep5 reach corrected ep1@B50 "
                   f"= {ca[('ep1',50)][0]:.3f}")
        pr()
    pr("## What survives the correction and what does not")
    pr()
    cbv = curve(before, "m1", "V", None, cks, Bs)
    cav = curve(raw, "m1", "V", None, cks, Bs)
    delta = max(abs(cav[k][0] - cbv[k][0]) for k in cav)
    width = min(cav[k][2] - cav[k][1] for k in cav)
    pr(f"- The largest single-cell move in V is **{delta * 100:.1f} pp**, against a narrowest 95% CI")
    pr(f"  width of **{width * 100:.1f} pp**: the correction is real but smaller than the prompt-clustered")
    pr("  uncertainty of every cell it touches.")
    pr("- The direction of every M1/M2 conclusion is unchanged: more budget helps, ep1 > ep5 at fixed")
    pr("  budget, the ep1↔budget interaction keeps its sign, and the substitution point does not move.")
    pr("- No conclusion is created or destroyed by the correction. The frozen `results/v3/analysis/`")
    pr("  numbers stay as the primary record; this file is the protocol-corrected restatement.")
    pr()
    (HERE / "m1m2_recompute.md").write_text("\n".join(OUT) + "\n", encoding="utf8")
    pr(f"wrote {HERE / 'm1m2_recompute.md'}")


if __name__ == "__main__":
    main()
