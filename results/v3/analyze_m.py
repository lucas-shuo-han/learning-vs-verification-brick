"""M1/M2 analysis (research directive "Training vs. Test-Time Verification", frozen protocol ai_review9/gpt_r3.md).
Outputs (results/v3/analysis/): per_sample.tsv, stats.md, fig_validity.png, fig_semantic_<src>.png, fig_joint_<src>.png
Semantic sources: 'clip' (all renderable outputs) and 'j1','j2','both' (two blind judges, VLM30 x seed0 slice + M2 seed0 only).
Unit of resampling = prompt; for each prompt the 3 seeds are averaged; all checkpoint/budget/seed pairings kept.
Gurobi 'timeout' counts as not-confirmed-valid (in the denominator)."""
import json, glob, random, re, statistics as S
from pathlib import Path
O = Path(__file__).parent; A = O / "analysis"; A.mkdir(exist_ok=True); R = O.parents[1]
exec(re.search(r"CAT = \{.*?\}", open(R / "results/v2/recog/build.py", encoding="utf8").read(), re.S).group(0))
import sys; sys.path.insert(0, str(R))
from brickexp.data import load_split
lab = {r["structure_id"]: CAT[r["category_id"]] for r in load_split("test")}
G = json.load(open(O / "gurobi_v2.json")); RN = json.load(open(O / "render.json")) if (O / "render.json").exists() else {}
C = json.load(open(O / "clip.json")) if (O / "clip.json").exists() else {}
JM = O / "judge_slice" / "mapping_DO_NOT_READ.json"
J = {}
if JM.exists():
    jt = [{l.split("\t")[0]: l.strip().split("\t")[1:] for l in open(O / "judge_slice" / f"judge{j}.tsv", encoding="utf8") if l.strip()} for j in (1, 2)]
    for m in json.load(open(JM)):
        if all(m["blind_id"] in t for t in jt): J[m["key"]] = [t[m["blind_id"]][0] for t in jt]
CP = A / "clip_pred.json"; PRED = json.load(open(CP)) if CP.exists() else {}  # frozen calibrated margin rule (analyze_extra.py)
SP = O / "judge_slice" / "slice_keys.json"; SLICE = set(json.load(open(SP))) if SP.exists() else set()
rows = []
for f in sorted(glob.glob(str(O / "eval_m[12]_*.jsonl"))):
    stem = Path(f).stem; exp, ck, B, sd = re.match(r"eval_(m[12])_(snap_\d+)_B(\d+)_s(\d)", stem).groups()
    for r in map(json.loads, open(f, encoding="utf8")):
        k = f"{stem}|{r['structure_id']}"; L = lab[r["structure_id"]]; g = G.get(k, {})
        row = {"key": k, "exp": exp, "ckpt": {"snap_237": "ep1", "snap_1185": "ep5"}[ck], "budget": int(B), "seed": int(sd),
               "prompt": r["structure_id"], "label": L, "end": r["end"], "n_bricks": r["n_bricks"], "tokens": r["tokens"],
               "validator_calls": r["checks"], "rejections": r["rejections_used"], "fallback": r["fallback_reason"],
               "fallback_step": r["fallback_step"], "gurobi": g.get("failure", "missing") if not g.get("ok") else "ok",
               "V": int(bool(g.get("ok"))), "renderable": int(bool(RN.get(k, {}).get("renderable")))}
        c = C.get(k); row["clip_top1"] = c["top1"] if c else ""; row["S_clip"] = PRED[k] if PRED else ""
        if k in J: row["j1"], row["j2"] = J[k]; row["S_j1"] = int(J[k][0] == L); row["S_j2"] = int(J[k][1] == L); row["S_both"] = row["S_j1"] * row["S_j2"]
        elif k in SLICE and not row["renderable"]:  # generation failure stays in the denominator; a missing judgment does not
            row["j1"] = row["j2"] = "unrenderable"; row["S_j1"] = row["S_j2"] = row["S_both"] = 0
        if k in SLICE: assert "S_both" in row, "missing judgment " + k
        rows.append(row)
cols = list(dict.fromkeys(c for r in rows for c in r))
with open(A / "per_sample.tsv", "w", encoding="utf8") as f:
    f.write("\t".join(cols) + "\n")
    for r in rows: f.write("\t".join(str(r.get(c, "")) for c in cols) + "\n")
if "--table-only" in sys.argv: sys.exit()
assert PRED, "run --table-only then analyze_extra.py --calibrate first"
out = []
def pr(s=""): out.append(s); print(s)
def cell(exp, ck, B, metric, src=None):
    """per-prompt mean over seeds of metric; returns dict prompt->mean (only rows with metric available)"""
    d = {}
    for r in rows:
        if r["exp"] == exp and r["ckpt"] == ck and r["budget"] == B:
            if metric == "V": v = r["V"]
            elif metric == "S": v = r.get("S_" + src)
            else: v = (r["V"] * r["S_" + src]) if ("S_" + src) in r else None
            if v is None: continue
            d.setdefault(r["prompt"], []).append(v)
    return {p: S.mean(v) for p, v in d.items()}
def boot(fn, prompts, n=10000):
    rng = random.Random(0); xs = sorted(fn([rng.choice(prompts) for _ in prompts]) for _ in range(n)); return xs[int(.025 * n)], xs[int(.975 * n)]
def curve(exp, metric, src, cks, Bs):
    res = {}
    for ck in cks:
        for B in Bs:
            d = cell(exp, ck, B, metric, src)
            if not d: continue
            ps = list(d); m = S.mean(d.values()); lo, hi = boot(lambda s: S.mean(d[p] for p in s), ps)
            cnt = sum(r["V"] if metric == "V" else (r.get("S_" + src) if metric == "S" else r["V"] * r.get("S_" + src, 0))
                      for r in rows if r["exp"] == exp and r["ckpt"] == ck and r["budget"] == B and (metric == "V" or ("S_" + src) in r))
            nn = sum(1 for r in rows if r["exp"] == exp and r["ckpt"] == ck and r["budget"] == B and (metric == "V" or ("S_" + src) in r))
            res[(ck, B)] = (m, lo, hi, cnt, nn, d)
    return res
def diff(dA, dB):  # paired by prompt: mean(dA - dB)
    ps = sorted(set(dA) & set(dB)); m = S.mean(dA[p] - dB[p] for p in ps); lo, hi = boot(lambda s: S.mean(dA[p] - dB[p] for p in s), ps); return m, lo, hi, len(ps)
def did(c, a, b):  # interaction [ep5(b)-ep5(a)] - [ep1(b)-ep1(a)]
    ks = [c[("ep5", b)][5], c[("ep5", a)][5], c[("ep1", b)][5], c[("ep1", a)][5]]; ps = sorted(set.intersection(*map(set, ks)))
    f = lambda s: S.mean((ks[0][p] - ks[1][p]) - (ks[2][p] - ks[3][p]) for p in s)
    lo, hi = boot(f, ps); return f(ps), lo, hi, len(ps)
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
def plot(c, title, fn, Bs):
    fig, ax = plt.subplots(figsize=(4.6, 3.4)); xs = list(range(len(Bs)))
    for ck, col in (("ep1", "#999999"), ("ep5", "#1f5fa8")):
        if (ck, Bs[0]) not in c: continue
        m = [c[(ck, B)][0] for B in Bs]; lo = [c[(ck, B)][1] for B in Bs]; hi = [c[(ck, B)][2] for B in Bs]
        ax.plot(xs, m, "o-", color=col, label=ck); ax.fill_between(xs, lo, hi, color=col, alpha=.18)
    ax.set_xticks(xs, [str(B) for B in Bs]); ax.set_xlabel("validator budget B (max rejections per structure)")
    ax.set_ylabel(title); ax.set_ylim(0, None); ax.legend(frameon=False); ax.set_title(title + " (eval90, 3 seeds, 95% prompt-bootstrap CI)", fontsize=8)
    fig.tight_layout(); fig.savefig(A / fn, dpi=160); plt.close(fig)
Bs = [0, 1, 10, 50]; cks = ["ep1", "ep5"]
pr("# M1 / M2 results (auto-generated by analyze_m.py)\n")
pr("Counts are raw successes / outputs; rates are per-prompt seed-means; CI = 95% percentile bootstrap over prompts (10,000).\n")
for metric, srcs in (("V", [None]), ("S", ["clip", "j1", "j2", "both"]), ("J", ["clip", "j1", "j2", "both"])):
    for src in srcs:
        c = curve("m1", metric, src, cks, Bs)
        if not c: continue
        name = {"V": "Physical validity (Gurobi)", "S": f"Semantic recognition [{src}]", "J": f"Joint success [{src}]"}[metric]
        pr(f"## {name}"); pr("| ckpt | " + " | ".join(f"B={B}" for B in Bs) + " |"); pr("|---|" + "---|" * len(Bs))
        for ck in cks: pr(f"| {ck} | " + " | ".join(f"{c[(ck,B)][0]:.3f} [{c[(ck,B)][1]:.3f},{c[(ck,B)][2]:.3f}] ({c[(ck,B)][3]}/{c[(ck,B)][4]})" if (ck, B) in c else "-" for B in Bs) + " |")
        if all((ck, B) in c for ck in cks for B in (0, 50)):
            tg = [diff(c[("ep5", B)][5], c[("ep1", B)][5]) for B in Bs if ("ep5", B) in c]
            pr("- Training gain ep5−ep1 at each B: " + "; ".join(f"B={B}: {m:+.3f} [{lo:+.3f},{hi:+.3f}]" for B, (m, lo, hi, n) in zip(Bs, tg)))
            for ck in cks:
                vg = diff(c[(ck, 50)][5], c[(ck, 0)][5]); pr(f"- Verification gain B50−B0 for {ck}: {vg[0]:+.3f} [{vg[1]:+.3f},{vg[2]:+.3f}] (n={vg[3]})")
            dd = did(c, 0, 50); pr(f"- Interaction (diff-in-diff, B 0→50, ep5 vs ep1): {dd[0]:+.3f} [{dd[1]:+.3f},{dd[2]:+.3f}] (n={dd[3]} prompts)")
            sub = [(B, c[("ep5", B)][0]) for B in Bs]; e1max = max(c[("ep1", B)][0] for B in Bs)
            reach = [B for B, m in sub if m >= c[("ep1", 50)][0]]
            pr(f"- Substitution: ep1@B50 = {c[('ep1',50)][0]:.3f}; smallest B at which ep5 point estimate ≥ that: {reach[0] if reach else 'none'}"
               + (f" (ep5@B{reach[0]} − ep1@B50 = " + "{:+.3f} [{:+.3f},{:+.3f}])".format(*diff(c[('ep5', reach[0])][5], c[('ep1', 50)][5])[:3]) if reach else ""))
        pr()
        fn = {"V": "fig_validity.png", "S": f"fig_semantic_{src}.png", "J": f"fig_joint_{src}.png"}[metric]
        plot(c, name, fn, Bs)
# M2 replication: ep5, B0 vs B50, final42
pr("## M2 independent confirmation (final42, ep5, B=0 vs 50)")
for metric, src in (("V", None), ("S", "clip"), ("J", "clip"), ("S", "both"), ("J", "both")):
    c = curve("m2", metric, src, ["ep5"], [0, 50])
    if len(c) < 2: continue
    vg = diff(c[("ep5", 50)][5], c[("ep5", 0)][5])
    pr(f"- {metric}[{src}]: B0 {c[('ep5',0)][0]:.3f} ({c[('ep5',0)][3]}/{c[('ep5',0)][4]}) → B50 {c[('ep5',50)][0]:.3f} ({c[('ep5',50)][3]}/{c[('ep5',50)][4]}); gain {vg[0]:+.3f} [{vg[1]:+.3f},{vg[2]:+.3f}]")
# cost: nominal budget vs real inference cost
pr("\n## Inference cost (M1; mean per output)")
pr("| ckpt | B | validator calls | rejections used | tokens | fallback: budget_exhausted / step_cap / none |"); pr("|---|---|---|---|---|---|")
for ck in cks:
    for B in Bs:
        rr = [r for r in rows if r["exp"] == "m1" and r["ckpt"] == ck and r["budget"] == B]
        fb = [sum(r["fallback"] == x for r in rr) for x in ("budget_exhausted", "step_cap")]; none = sum(r["fallback"] is None for r in rr)
        if B == 0: fb = ["n/a"] * 2; none = "n/a"
        pr(f"| {ck} | {B} | {S.mean(r['validator_calls'] for r in rr):.1f} | {S.mean(r['rejections'] for r in rr):.1f} | {S.mean(r['tokens'] for r in rr):.0f} | {fb[0]} / {fb[1]} / {none} |")
# judge agreement
js = [r for r in rows if "S_j1" in r]
if js:
    pr(f"\n## Judge agreement (slice, n={len(js)}): same top-1 label {S.mean(r['j1']==r['j2'] for r in js):.2f}; correctness agree {S.mean(r['S_j1']==r['S_j2'] for r in js):.2f}; "
       f"j1 acc {S.mean(r['S_j1'] for r in js):.3f}, j2 acc {S.mean(r['S_j2'] for r in js):.3f}; CLIP acc on same {S.mean(r['S_clip'] for r in js):.3f}")
pr(f"\nGurobi statuses: " + json.dumps({k: sum(r['gurobi'] == k for r in rows) for k in sorted({r['gurobi'] for r in rows})}))
(A / "stats.md").write_text("\n".join(out), encoding="utf8")
