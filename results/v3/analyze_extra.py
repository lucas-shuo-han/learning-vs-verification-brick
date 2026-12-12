"""Frozen-protocol extras (ANALYSIS_PROTOCOL.md): OpenCLIP calibration, transition matrices, correction coverage,
reference/anchor recognition. Run after analyze_m.py (reads analysis/per_sample.tsv) and after the judge slice is scored.
Writes analysis/extra.md and analysis/clip_decision.json."""
import json, random, re, statistics as S, csv
from pathlib import Path
O = Path(__file__).parent; A = O / "analysis"; R = O.parents[1]
CATS = ["basket", "bed", "bench", "birdhouse", "bookshelf", "bottle", "bowl", "bus", "camera", "car", "chair", "guitar",
        "jar", "mug", "piano", "pot", "sofa", "table", "tower", "train", "vessel"]
rows = list(csv.DictReader(open(A / "per_sample.tsv", encoding="utf8"), delimiter="\t"))
for r in rows:
    r["S_clip"] = r["S_clip"] or ""
    for k in ("budget", "seed", "V", "S_clip", "n_bricks", "rejections", "validator_calls"): r[k] = int(r[k]) if r.get(k, "") != "" else None
    for k in ("S_j1", "S_j2", "S_both"): r[k] = int(r[k]) if r.get(k, "") not in ("", None) else None
    r["fallback_step"] = int(r["fallback_step"]) if r["fallback_step"] not in ("", "None") else None
C = json.load(open(O / "clip.json"))
out = []
def pr(s=""): out.append(s); print(s)
def boot(fn, units, n=10000):
    rng = random.Random(0); xs = sorted(fn([rng.choice(units) for _ in units]) for _ in range(n)); return xs[int(.025 * n)], xs[int(.975 * n)]

# ---------- 1. OpenCLIP calibration on the M1 judge slice (target = both judges top-1 correct) ----------
sl = [r for r in rows if r["exp"] == "m1" and r["S_both"] is not None]
def margin(r):  # label score minus best other score (no CLIP score = not renderable -> very negative)
    c = C.get(r["key"])
    if not c: return -1.0
    sc = c["scores"]; i = CATS.index(r["label"]); return sc[i] - max(v for j, v in enumerate(sc) if j != i)
prompts = sorted({r["prompt"] for r in sl}); rng = random.Random(7); rng.shuffle(prompts)
folds = [set(prompts[i::5]) for i in range(5)]; pred = {}
for f in folds:
    tr = [r for r in sl if r["prompt"] not in f]; te = [r for r in sl if r["prompt"] in f]
    best = max(sorted({round(margin(r), 4) for r in tr}), key=lambda t: (S.mean([margin(r) >= t for r in tr if r["S_both"]] or [0]) +
                                                                       S.mean([margin(r) < t for r in tr if not r["S_both"]] or [0])) / 2)
    for r in te: pred[r["key"]] = int(margin(r) >= best)
pos = [r for r in sl if r["S_both"]]; neg = [r for r in sl if not r["S_both"]]
sens = S.mean(pred[r["key"]] for r in pos) if pos else float("nan"); spec = S.mean(1 - pred[r["key"]] for r in neg) if neg else float("nan")
bal = (sens + spec) / 2
cellgap = {}
for r in sl: cellgap.setdefault((r["ckpt"], r["budget"]), []).append((pred[r["key"]], r["S_both"]))
gaps = {k: abs(S.mean(p for p, _ in v) - S.mean(h for _, h in v)) for k, v in cellgap.items()}
passed = bal >= .75 and sens >= .70 and spec >= .70 and max(gaps.values()) <= .15
pr("## 1. OpenCLIP calibration (M1 judge slice, prompt-grouped 5-fold CV; target = both judges correct)")
pr(f"n={len(sl)} (positives {len(pos)}); balanced acc {bal:.3f}, sensitivity {sens:.3f}, specificity {spec:.3f}")
pr("per-cell |predicted − judged recognition|: " + ", ".join(f"{k[0]}/B{k[1]} {v:.3f}" for k, v in sorted(gaps.items())))
pr(f"**Decision: {'PASS — OpenCLIP full-matrix proxy is the main quantitative analysis' if passed else 'FAIL — judge slice is the main analysis; OpenCLIP exploratory only'}**")
json.dump({"pass": passed, "balanced_acc": bal, "sensitivity": sens, "specificity": spec, "max_cell_gap": max(gaps.values())}, open(A / "clip_decision.json", "w"), indent=1)

all_t = sorted({round(margin(r), 4) for r in sl})  # full-matrix rule: same selection, fitted once on the whole M1 slice
tf = max(all_t, key=lambda t: (S.mean([margin(r) >= t for r in pos] or [0]) + S.mean([margin(r) < t for r in neg] or [0])) / 2)
json.dump({r["key"]: int(margin(r) >= tf) for r in rows}, open(A / "clip_pred.json", "w"))
pr(f"full-matrix margin threshold (fitted on all slice items): {tf}")
import sys
if "--calibrate" in sys.argv: (A / "calibration.md").write_text("\n".join(out), encoding="utf8"); sys.exit()
# ---------- 2. transition matrices ----------
def state(r, src): s = r["S_" + src]; return None if s is None else f"{r['V']}{s}"
ST = ["00", "01", "10", "11"]
def matrix(pairs, title):
    pr(f"### {title}  (rows = from, cols = to; state = (physically valid, semantically correct); n={len(pairs)} pairs)")
    pr("| from \\ to | " + " | ".join(ST) + " |"); pr("|---|---|---|---|---|")
    for a in ST: pr(f"| {a} | " + " | ".join(str(sum(1 for x, y, _ in pairs if x == a and y == b)) for b in ST) + " |")
    if not pairs: return
    ps = sorted({p for _, _, p in pairs})
    for lab, cond in (("V gained (0x→1x)", lambda x, y: x[0] == "0" and y[0] == "1"), ("V lost (1x→0x)", lambda x, y: x[0] == "1" and y[0] == "0"),
                      ("S gained (x0→x1)", lambda x, y: x[1] == "0" and y[1] == "1"), ("S lost (x1→x0)", lambda x, y: x[1] == "1" and y[1] == "0"),
                      ("joint gained (→11 from non-11)", lambda x, y: x != "11" and y == "11"), ("joint lost (11→non-11)", lambda x, y: x == "11" and y != "11")):
        num = {p: sum(cond(x, y) for x, y, q in pairs if q == p) for p in ps}; den = {p: sum(q == p for _, _, q in pairs) for p in ps}
        f = lambda s: sum(num[p] for p in s) / sum(den[p] for p in s)
        lo, hi = boot(f, ps); pr(f"- {lab}: {sum(cond(x, y) for x, y, _ in pairs)} ({f(ps):.3f} [{lo:.3f},{hi:.3f}])")
key = {(r["exp"], r["ckpt"], r["budget"], r["seed"], r["prompt"]): r for r in rows}
srcs = (["clip"] if passed else []) + ["both"]
pr("\n## 2. Paired transition matrices")
for src in srcs:
    pr(f"\n**Semantic source: {src}**" + (" (all M1 pairs)" if src == "clip" else " (judged pairs only: VLM30 × seed 0)"))
    for ck in ("ep1", "ep5"):
        pairs = [(state(a, src), state(key[("m1", ck, 50, a["seed"], a["prompt"])], src), a["prompt"]) for a in rows
                 if a["exp"] == "m1" and a["ckpt"] == ck and a["budget"] == 0 and ("m1", ck, 50, a["seed"], a["prompt"]) in key]
        matrix([p for p in pairs if p[0] and p[1]], f"{ck}: B=0 → B=50")
    for B in (0, 50):
        pairs = [(state(a, src), state(key[("m1", "ep5", B, a["seed"], a["prompt"])], src), a["prompt"]) for a in rows
                 if a["exp"] == "m1" and a["ckpt"] == "ep1" and a["budget"] == B and ("m1", "ep5", B, a["seed"], a["prompt"]) in key]
        matrix([p for p in pairs if p[0] and p[1]], f"B={B}: ep1 → ep5")

# ---------- 3. correction coverage (endogenous, descriptive only) ----------
pr("\n## 3. Correction coverage (descriptive; endogenous to generation)")
pr("| ckpt | B | stop reason: budget_exhausted / step_cap / none(EOS under correction) | corrected bricks, median | share of structure corrected, median |"); pr("|---|---|---|---|---|")
for ck in ("ep1", "ep5"):
    for B in (1, 10, 50):
        rr = [r for r in rows if r["exp"] == "m1" and r["ckpt"] == ck and r["budget"] == B]
        cov = [(r["fallback_step"] if r["fallback_step"] is not None else r["n_bricks"]) for r in rr]
        share = [c / r["n_bricks"] if r["n_bricks"] else 0 for c, r in zip(cov, rr)]
        pr(f"| {ck} | {B} | {sum(r['fallback']=='budget_exhausted' for r in rr)} / {sum(r['fallback']=='step_cap' for r in rr)} / {sum(r['fallback'] in ('', 'None', None) for r in rr)} | {S.median(cov)} | {S.median(share):.2f} |")

# ---------- 4. reference & anchor recognition (same protocol) ----------
M = json.load(open(O / "judge_slice/mapping_DO_NOT_READ.json"))
jt = [{l.split("\t")[0]: l.strip().split("\t")[1:] for l in open(O / "judge_slice" / f"judge{j}.tsv", encoding="utf8") if l.strip()} for j in (1, 2)]
import sys; sys.path.insert(0, str(R))
exec(re.search(r"CAT = \{.*?\}", open(R / "results/v2/recog/build.py", encoding="utf8").read(), re.S).group(0))
from brickexp.data import load_split
lab = {r["structure_id"]: CAT[r["category_id"]] for r in load_split("test")}
pr("\n## 4. Anchors (same render + judges)")
for g in ("anchor",):
    ms = [m for m in M if m["group"] == g and all(m["blind_id"] in t for t in jt)]
    c = [[int(jt[j][m["blind_id"]][0] == lab[m["key"]]) for j in (0, 1)] for m in ms]
    pr(f"- {g}: n={len(ms)}; j1 {sum(x[0] for x in c)}/{len(c)}, j2 {sum(x[1] for x in c)}/{len(c)}, both {sum(x[0] and x[1] for x in c)}/{len(c)}")
(A / "extra.md").write_text("\n".join(out), encoding="utf8")
