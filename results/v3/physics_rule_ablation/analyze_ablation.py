"""Rule-ablation analysis (2026-11-29 research decision).

Design
------
checkpoints ep1 (snap_237) / ep5 (snap_1185) x conditions
    B0         single-pass whole-structure readout, no step rule can fire
    B50_sup    validator budget 50 with the old step below-support rule R2
    B50_nosup  validator budget 50 with R2 removed (R1 untouched)
x prompts dev30 (data/splits/p4_val30.jsonl) x seeds 0,1,2.

Metrics, all on the final structure
    V  physical validity = corrected Gurobi verdict (gurobi_ablation.json)
    S  frozen-OpenCLIP top-1 recognition (exploratory; no calibration transfer)
    J  V * S  -- joint success
Statistics: unit of resampling is the prompt; the 3 seeds of a prompt are averaged first, then a
95% percentile bootstrap over the 30 prompts (10,000 draws), exactly as analyze_m.py does.

Outputs (results/v3/physics_rule_ablation/): per_sample.tsv, stats_ablation.md, three figures.
"""
from __future__ import annotations

import json
import os
import random
import statistics as S
from pathlib import Path

HERE = Path(__file__).resolve().parent
# ABL_HOME lets the whole analysis be exercised on a fixture in a temp dir, so that a test run
# never leaves per_sample.tsv / figures in the real results directory.
HOME = Path(os.environ["ABL_HOME"]) if os.environ.get("ABL_HOME") else HERE
RUNS = Path(os.environ["ABL_RUNS"]) if os.environ.get("ABL_RUNS") else HERE / "runs"
ROOT = HERE.parents[2]
CATS = ["basket", "bed", "bench", "birdhouse", "bookshelf", "bottle", "bowl", "bus", "camera", "car", "chair",
        "guitar", "jar", "mug", "piano", "pot", "sofa", "table", "tower", "train", "vessel"]
CONDS = ["B0", "B50_sup", "B50_nosup"]
CKS = ["ep1", "ep5"]
OUT = []
REASONS: dict = {}
SEEDS_N = 0


def pr(s=""):
    OUT.append(str(s))
    print(s, flush=True)


def load():
    G = json.loads((HOME / "gurobi_ablation.json").read_text()) if (HOME / "gurobi_ablation.json").exists() else {}
    R = json.loads((HOME / "render_ablation.json").read_text()) if (HOME / "render_ablation.json").exists() else {}
    C = json.loads((HOME / "clip_ablation.json").read_text()) if (HOME / "clip_ablation.json").exists() else {}
    lab = {}
    import re as _re
    _ns = {}
    exec(_re.search(r"CAT = \{.*?\}",
                    (ROOT / "results/v2/recog/build.py").read_text(encoding="utf8"), _re.S).group(0), _ns)
    CAT = _ns["CAT"]
    for ln in (ROOT / "data/splits/p4_val30.jsonl").read_text(encoding="utf8").splitlines():
        if ln.strip():
            r = json.loads(ln)
            lab[r["structure_id"]] = CAT[r["category_id"]]
    rows = []
    import re as _re
    pat = _re.compile(r"^eval_ruleab_(ep[0-9]+)_(B[0-9]+(?:_sup|_nosup)?)_s([0-9]+)$")
    for f in sorted((RUNS).glob("eval_ruleab_*.jsonl")):
        stem = f.stem
        m = pat.match(stem)
        if not m:
            raise SystemExit(f"unexpected run file name: {stem}")
        ck, cond, sd = m.groups()
        for ln in f.read_text(encoding="utf8").splitlines():
            if not ln.strip():
                continue
            r = json.loads(ln)
            k = f"{stem}|{r['structure_id']}"
            g = G.get(k, {})
            c = C.get(k)
            L = lab[r["structure_id"]]
            cnt = REASONS.setdefault((ck, cond), {})
            for e in (r.get("log") or []):
                cnt[e["res"]] = cnt.get(e["res"], 0) + 1
            rows.append({
                "key": k, "ckpt": ck, "cond": cond, "seed": int(sd.lstrip("s")), "prompt": r["structure_id"],
                "label": L, "end": r["end"], "n_bricks": r["n_bricks"], "tokens": r["tokens"],
                "checks": r["checks"], "rejections": r["rejections_used"],
                "fallback": r["fallback_reason"], "fallback_step": r["fallback_step"],
                "n_free_lines": r.get("n_free_lines", 0),
                "gurobi": (g.get("failure") or "missing"), "V": int(bool(g.get("ok"))),
                "U": int(g.get("failure") == "checker_error"),
                "V_alt": int(bool(g.get("ok")) or g.get("failure") == "checker_error"),
                "gurobi_runtime": g.get("runtime", ""),
                "renderable": int(bool(R.get(k, {}).get("renderable"))),
                "clip_top1": c["top1"] if c else "", "S": int(bool(c) and c["top1"] == L),
                "margin": round(c["margin"], 4) if c else "",
            })
    return rows


def boot(fn, units, n=10000):
    rng = random.Random(0)
    xs = sorted(fn([rng.choice(units) for _ in units]) for _ in range(n))
    return xs[int(.025 * n)], xs[int(.975 * n)]


def cell(rows, ck, cond, metric):
    d = {}
    for r in rows:
        if r["ckpt"] == ck and r["cond"] == cond:
            if metric == "V":
                v = r["V"]
            elif metric == "S":
                v = r["S"]
            elif metric == "J":
                v = r["V"] * r["S"]
            else:
                v = r[metric]
            d.setdefault(r["prompt"], []).append(v)
    return {p: S.mean(v) for p, v in d.items()}


def curve(rows, metric):
    out = {}
    for ck in CKS:
        for cond in CONDS:
            d = cell(rows, ck, cond, metric)
            if not d:
                continue
            ps = list(d)
            m = S.mean(d.values())
            lo, hi = boot(lambda s: S.mean(d[p] for p in s), ps)
            sub = [r for r in rows if r["ckpt"] == ck and r["cond"] == cond]
            out[(ck, cond)] = (m, lo, hi, len(ps), sub, d)
    return out


def diff(dA, dB):
    ps = sorted(set(dA) & set(dB))
    f = lambda s: S.mean(dA[p] - dB[p] for p in s)
    lo, hi = boot(f, ps)
    return f(ps), lo, hi, len(ps)


def did(c, ck_hi, ck_lo, cond_hi, cond_lo):
    ks = [c[(ck_hi, cond_hi)][5], c[(ck_hi, cond_lo)][5], c[(ck_lo, cond_hi)][5], c[(ck_lo, cond_lo)][5]]
    ps = sorted(set.intersection(*map(set, ks)))
    f = lambda s: S.mean((ks[0][p] - ks[1][p]) - (ks[2][p] - ks[3][p]) for p in s)
    lo, hi = boot(f, ps)
    return f(ps), lo, hi, len(ps)


def triple(c, cond_new, cond_old):
    """[ep5−ep1 gap under the new rule] − [ep5−ep1 gap under the old rule].

    This is the same quantity as interaction(new) − interaction(old), because the B=0 terms cancel:
        [(5,n)-(5,0)]-[(1,n)-(1,0)]  -  ([(5,o)-(5,0)]-[(1,o)-(1,0)])  =  (5,n)-(1,n) - [(5,o)-(1,o)]
    Bootstrapped over prompts like every other contrast.
    """
    d5n, d1n = c[("ep5", cond_new)][5], c[("ep1", cond_new)][5]
    d5o, d1o = c[("ep5", cond_old)][5], c[("ep1", cond_old)][5]
    ps = sorted(set(d5n) & set(d1n) & set(d5o) & set(d1o))

    def f(s):
        return S.mean(((d5n[p] - d1n[p]) - (d5o[p] - d1o[p])) for p in s)

    lo, hi = boot(f, ps)
    return f(ps), lo, hi, len(ps)


def main():
    rows = load()
    A = HOME
    cols = list(dict.fromkeys(c for r in rows for c in r))
    with open(A / "per_sample.tsv", "w", encoding="utf8") as f:
        f.write("\t".join(cols) + "\n")
        for r in rows:
            f.write("\t".join(str(r.get(c, "")) for c in cols) + "\n")
    pr("# Rule ablation: step below-support rule (R2) on/off at B=50")
    pr()
    global SEEDS_N
    seeds = sorted({r["seed"] for r in rows})
    SEEDS_N = len(seeds)
    n_prompts = len({r["prompt"] for r in rows})
    per_cell = len(rows) / max(len(CKS) * len(CONDS), 1)
    pr(f"Outputs: {len(rows)} = {len(CKS)} checkpoints x {len(CONDS)} conditions x "
       f"{len(seeds)} seed(s) {seeds} x {n_prompts} dev30 prompts ({per_cell:.0f} rows per cell).")
    pr("V = corrected Gurobi verdict on the final structure. S = frozen-OpenCLIP top-1 (exploratory).")
    pr("J = V x S. Rates are per-prompt seed-means; CI = 95% percentile bootstrap over the 30 prompts.")
    pr()
    for metric, name, fn in (("V", "Physical validity V (Gurobi)", "fig_validity.png"),
                            ("J", "Joint success J = V x S_clip", "fig_joint.png"),
                            ("S", "Semantic recognition S (OpenCLIP top-1)", "fig_semantic.png")):
        c = curve(rows, metric)
        if not c:
            continue
        pr(f"## {name}")
        pr()
        pr("| ckpt | B=0 | B=50, R2 on | B=50, R2 off |")
        pr("|---|---|---|---|")
        for ck in CKS:
            vals = []
            for cond in CONDS:
                if (ck, cond) in c:
                    m, lo, hi, n, sub, _ = c[(ck, cond)]
                    hit = sum(int(r["V"] * r["S"] if metric == "J" else (r["S"] if metric == "S" else r["V"]))
                              for r in sub)
                    vals.append(f"{m:.3f} [{lo:.3f},{hi:.3f}] ({hit}/{len(sub)})")
                else:
                    vals.append("-")
            pr(f"| {ck} | " + " | ".join(vals) + " |")
        pr()
        for ck in CKS:
            for cond in ("B50_sup", "B50_nosup"):
                if (ck, cond) in c and (ck, "B0") in c:
                    d = diff(c[(ck, cond)][5], c[(ck, "B0")][5])
                    pr(f"- verification gain {ck}, {cond} −B0: {d[0]:+.3f} [{d[1]:+.3f},{d[2]:+.3f}]")
        for cond in CONDS:
            if all((ck, cond) in c for ck in CKS):
                d = diff(c[("ep5", cond)][5], c[("ep1", cond)][5])
                pr(f"- training gain ep5 −ep1 at {cond}: {d[0]:+.3f} [{d[1]:+.3f},{d[2]:+.3f}]")
        for cond in ("B50_sup", "B50_nosup"):
            if all((ck, cond) in c for ck in CKS) and all((ck, "B0") in c for ck in CKS):
                dd = did(c, "ep5", "ep1", cond, "B0")
                pr(f"- interaction under **{cond}**: {dd[0]:+.3f} [{dd[1]:+.3f},{dd[2]:+.3f}] (n={dd[3]})")
        if all((ck, co) in c for ck in CKS for co in CONDS):
            a = did(c, "ep5", "ep1", "B50_sup", "B0")
            b = did(c, "ep5", "ep1", "B50_nosup", "B0")
            tr = triple(c, "B50_nosup", "B50_sup")
            pr(f"- **change in interaction** (new − old): {tr[0]:+.3f} [{tr[1]:+.3f},{tr[2]:+.3f}] "
               f"(n={tr[3]}); old {a[0]:+.3f}, new {b[0]:+.3f}")
        pr()
        plot(c, name, fn)
    # ---- verdict resolution: primary analysis counts unresolved as invalid; sensitivity as valid
    pr("## Verdict resolution and sensitivity")
    pr()
    pr("| ckpt | condition | confirmed valid | confirmed invalid | unresolved | missing | V (unresolved=invalid) | V (unresolved=valid) |")
    pr("|---|---|---|---|---|---|---|---|")
    for ck in CKS:
        for cond in CONDS:
            sub = [r for r in rows if r["ckpt"] == ck and r["cond"] == cond]
            if not sub:
                continue
            cv = sum(r["V"] for r in sub)
            un = sum(r["U"] for r in sub)
            mi = sum(1 for r in sub if r["gurobi"] == "missing")
            inv = len(sub) - cv - un - mi
            pr(f"| {ck} | {cond} | {cv} | {inv} | {un} | {mi} | {cv / len(sub):.3f} | {(cv + un) / len(sub):.3f} |")
    pr()
    alt = curve(rows, "V_alt")
    if alt:
        pr("Sensitivity: unresolved Gurobi verdicts counted as **valid** instead of invalid.")
        for ck in CKS:
            if all((ck, co) in alt for co in CONDS):
                cells = "  ".join(f"{co} {alt[(ck, co)][0]:.3f} [{alt[(ck, co)][1]:.3f},{alt[(ck, co)][2]:.3f}]"
                                  for co in CONDS)
                pr(f"- {ck}: {cells}")
        for cond in CONDS:
            if all((ck, cond) in alt for ck in CKS):
                d = diff(alt[("ep5", cond)][5], alt[("ep1", cond)][5])
                pr(f"- ep5 minus ep1 at {cond}: {d[0]:+.3f} [{d[1]:+.3f},{d[2]:+.3f}]")
        if all((ck, co) in alt for ck in CKS for co in CONDS):
            a = did(alt, "ep5", "ep1", "B50_sup", "B0")
            b = did(alt, "ep5", "ep1", "B50_nosup", "B0")
            tr = triple(alt, "B50_nosup", "B50_sup")
            pr(f"- change in interaction (new minus old): {tr[0]:+.3f} [{tr[1]:+.3f},{tr[2]:+.3f}] "
               f"(old {a[0]:+.3f} -> new {b[0]:+.3f})")
    pr()
    # ---- rejection reasons, straight from the per-candidate log each run keeps
    pr("## Rejection reasons (every candidate the validator saw)")
    pr()
    REASON_ORDER = ["unsupported", "collision", "out_of_bounds", "dims", "format", "truncated"]
    pr("| ckpt | condition | " + " | ".join(REASON_ORDER) + " | eos | total candidates |")
    pr("|---|---|" + "---|" * (len(REASON_ORDER) + 2))
    for ck in CKS:
        for cond in CONDS:
            cnt = REASONS.get((ck, cond))
            if not cnt:
                continue
            tot = sum(cnt.values())
            pr(f"| {ck} | {cond} | " + " | ".join(str(cnt.get(k, 0)) for k in REASON_ORDER)
               + f" | {cnt.get('eos', 0)} | {tot} |")
    pr()
    pr("`unsupported` is R2. It must be 0 in B50_nosup and 0 in B0 (B0 never consults the rule).")
    pr("The other five are R1 and must stay non-zero in every condition that runs the loop.")
    pr()
    # mechanism / cost
    pr("## Mechanism and cost (M1-style table)")
    pr()
    pr("| ckpt | condition | bricks | tokens | validator calls | rejections used | prompts with >=1 rejection | end=reject_exhausted | fallback budget_exhausted / step_cap / none | budget_exhausted % | step_cap % |")
    pr("|---|---|---|---|---|---|---|---|---|---|")
    for ck in CKS:
        for cond in CONDS:
            sub = [r for r in rows if r["ckpt"] == ck and r["cond"] == cond]
            if not sub:
                continue
            ends = {}
            for r in sub:
                ends[r["end"]] = ends.get(r["end"], 0) + 1
            rej = sum(ends.get(k, 0) for k in ends if str(k).startswith("reject_exhausted"))
            fb = [sum(r["fallback"] == x for r in sub) for x in ("budget_exhausted", "step_cap")]
            none = sum(r["fallback"] is None for r in sub)
            hit = {r["prompt"] for r in sub if (r["rejections"] or 0) > 0}
            cover = len(hit) / len({r["prompt"] for r in sub})
            pr(f"| {ck} | {cond} | {S.mean(r['n_bricks'] for r in sub):.1f} | "
               f"{S.mean(r['tokens'] for r in sub):.0f} | {S.mean(r['checks'] for r in sub):.1f} | "
               f"{S.mean(r['rejections'] for r in sub):.1f} | {cover:.2f} | {rej} | {fb[0]} / {fb[1]} / {none} | {100 * fb[0] / len(sub):.1f} | {100 * fb[1] / len(sub):.1f} |")
    pr()
    pr("## End-reason counts")
    pr()
    for ck in CKS:
        for cond in CONDS:
            sub = [r for r in rows if r["ckpt"] == ck and r["cond"] == cond]
            if not sub:
                continue
            pr(f"- {ck}/{cond}: end counts " + json.dumps({k: v for k, v in sorted(
                __import__("collections").Counter(r["end"] for r in sub).items(), key=lambda x: -x[1])}))
    pr()
    # ---- resource cost (GPU figures come from the kernel's own RUNS.jsonl, not from estimates)
    pr("## Cost")
    pr()
    for jl in sorted((HOME / "kaggle_output").glob("*/RUNS.jsonl")):
        gpu = wall = 0.0
        n = 0
        for ln in jl.read_text(encoding="utf8").splitlines():
            if not ln.strip():
                continue
            r = json.loads(ln)
            if r.get("skipped") or "exception" in r:
                continue
            gpu += r.get("gpu_seconds") or 0
            wall += r.get("wall_s") or 0
            n += 1
        pr(f"- {jl.parent.name}: {n} generation runs, {gpu / 60:.1f} GPU-min "
           f"(sum of per-run gpu_seconds), {wall / 60:.1f} wall-min inside those runs")
    tok = sum(r["tokens"] for r in rows)
    grb = [float(r["gurobi_runtime"]) for r in rows if r["gurobi_runtime"] != ""]
    pr(f"- generated tokens: {tok}; mean {S.mean(r['tokens'] for r in rows):.0f} per output "
       f"({sum(r['n_bricks'] for r in rows)} bricks total)")
    if grb:
        pr(f"- Gurobi: {len(grb)} solves, {sum(grb) / 3600:.2f} single-threaded CPU-hours, "
           f"max {max(grb):.1f}s")
    pr()
    (A / "stats_ablation.md").write_text("\n".join(OUT) + "\n", encoding="utf8")
    pr(f"wrote {A / 'stats_ablation.md'}")


def plot(c, title, fn):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(4.8, 3.4))
    xs = list(range(len(CONDS)))
    for ck, col in (("ep1", "#999999"), ("ep5", "#1f5fa8")):
        m = [c[(ck, co)][0] for co in CONDS if (ck, co) in c]
        lo = [c[(ck, co)][1] for co in CONDS if (ck, co) in c]
        hi = [c[(ck, co)][2] for co in CONDS if (ck, co) in c]
        if not m:
            continue
        ax.plot(xs[:len(m)], m, "o-", color=col, label=ck)
        ax.fill_between(xs[:len(m)], lo, hi, color=col, alpha=.18)
    ax.set_xticks(xs, ["B=0\n(free)", "B=50\nR2 on", "B=50\nR2 off"])
    ax.set_ylabel(title)
    ax.set_ylim(0, 1)
    ax.legend(frameon=False)
    ax.set_title(title + f" (dev30, {SEEDS_N} seed(s), 95% prompt-bootstrap CI)", fontsize=8)
    fig.tight_layout()
    fig.savefig(HOME / fn, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
