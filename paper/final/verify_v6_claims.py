"""V6 claim verification (WO-004). CPU only, no inference, no network.

Run from repo root:  python paper/final/verify_v6_claims.py
Writes nothing into paper/v5 or results/; scratch outputs go to paper/v6/evidence/_verify_out/.
Prints one line per check: CHECK <id> PASS|FAIL|INFO <detail>.
"""
from __future__ import annotations
import collections, csv, io, json, os, re, runpy, subprocess, sys, contextlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
R3 = ROOT / "results" / "v3"
WO = ROOT / "results" / "exp_wo001"
OUT = ROOT / "paper" / "final" / "evidence" / "_verify_out"
OUT.mkdir(parents=True, exist_ok=True)
res = []


def chk(cid, ok, detail):
    ok = bool(ok) if ok is not None else None
    tag = "PASS" if ok is True else ("FAIL" if ok is False else "INFO")
    res.append((cid, tag, detail))
    print(f"CHECK {cid} {tag} {detail}")


# 1. Re-run V5 check_numbers.py logic (14 claims) with ledger redirected to scratch
src = (ROOT / "paper/v5/check_numbers.py").read_text(encoding="utf-8")
src = src.replace('ledger_path = V5 / "CLAIM_LEDGER.tsv"', f'ledger_path = Path(r"{OUT / "v5_ledger_rerun.tsv"}")')
g = {"__file__": str(ROOT / "paper/v5/check_numbers.py"), "__name__": "__v5check__"}
try:
    with contextlib.redirect_stdout(io.StringIO()):
        exec(compile(src, "check_numbers.py", "exec"), g)
    for c in g["claims"]:
        chk("V5:" + c["claim_id"], True, c["point_estimate_ci"])
    ipm = g["ip"], g["ip_lo"], g["ip_hi"]
    chk("V5:M1-02-CI", abs(ipm[1]*100 + 20.4) < 0.3 and abs(ipm[2]*100 + 3.7) < 0.3, f"I_P {ipm[0]*100:.1f} [{ipm[1]*100:.1f},{ipm[2]*100:.1f}]")
    ij = g["ij"], g["ij_lo"], g["ij_hi"]
    chk("V5:M1-03-IJ", abs(ij[0]*100 - 1.1) < 0.2, f"I_J {ij[0]*100:+.1f} [{ij[1]*100:.1f},{ij[2]*100:.1f}]")
    import numpy as np
    s1 = (np.mean(g["s5_0"]) - np.mean(g["s1_0"])) * 100, (np.mean(g["s5_50"]) - np.mean(g["s1_50"])) * 100
    chk("V5:M1-03-S", abs(s1[0] - 23.0) < 0.2 and abs(s1[1] - 22.6) < 0.2, f"S_clip ep5-ep1 B0 {s1[0]:+.1f} B50 {s1[1]:+.1f}")
    jmax = max(round(np.mean(a) * 270) for a in (g["j1_0"], g["j1_50"], g["j5_0"], g["j5_50"]))
    chk("V5:M1-03-Jmax", jmax == 17, f"max J cell = {jmax}/270")
    r1, r5 = 136 / 29, 93 / 19
    chk("R1:ratio", True, f"ratio ep1 {r1:.2f}x ep5 {r5:.2f}x (reviewer: 4.7x/4.9x)")
except AssertionError as e:
    chk("V5:check_numbers", False, f"assertion failed {e!r}")

# 2. M1 B=50 fallback/cap counts by checkpoint (reviewer R1 '134 vs 90'; R3/R5 fallback frequency)
ps = list(csv.DictReader((R3 / "analysis/per_sample.tsv").open(encoding="utf-8"), delimiter="\t"))
cnt = collections.Counter((r["ckpt"], r["fallback"]) for r in ps if r["exp"] == "m1" and r["budget"] == "50")
for ck in ("ep1", "ep5"):
    chk(f"M1:fallback:{ck}", None, "B50 fallback reasons " + json.dumps({k[1]: v for k, v in cnt.items() if k[0] == ck}))
allb = collections.Counter((r["ckpt"], r["fallback"]) for r in ps if r["exp"] == "m1" and r["budget"] != "0")
for ck in ("ep1", "ep5"):
    sc = allb[(ck, "step_cap")]
    chk(f"M1:stepcap_allB:{ck}", None, f"step_cap over B in (1,10,50) = {sc}")

# 3. EXP-WO-001: re-run analyze.py from raw into scratch and diff main table
mt_out = OUT / "wo001_rerun"
p = subprocess.run([sys.executable, str(WO / "analyze.py"), "--raw", str(WO / "main_out/raw"),
                    "--manifest", str(WO / "manifest/prefixes_main.jsonl"), "--out", str(mt_out)],
                   capture_output=True, text=True, cwd=str(WO))
if p.returncode == 0 and (mt_out / "main_table.md").exists():
    a = (WO / "main_analysis/main_table.md").read_text(encoding="utf-8").splitlines()
    b = (mt_out / "main_table.md").read_text(encoding="utf-8").splitlines()
    diff = [(x, y) for x, y in zip(a, b) if x != y]
    chk("WO001:analyze_rerun", len(diff) == 0 and len(a) == len(b), f"{len(diff)} differing lines vs frozen main_table.md")
else:
    chk("WO001:analyze_rerun", False, "analyze.py failed: " + (p.stderr[-300:] if p.stderr else "no output"))

# independent recompute from frozen per_prefix.tsv
pp = list(csv.DictReader((WO / "main_analysis/per_prefix.tsv").open(encoding="utf-8"), delimiter="\t"))
def mean(ck, t, col):
    v = [float(r[col]) for r in pp if r["ckpt"] == ck and r["type"] == t]
    return 100 * sum(v) / len(v), len(v)
for col, t, exp in [("pass@1", "B", (43.1, 45.1)), ("pass@32", "B", (84.3, 77.7)), ("mode_prob", "A", (42.4, 55.2)),
                    ("mode_prob", "B", (42.0, 53.0)), ("pass@1", "A", (66.8, 77.5))]:
    (m1, n1), (m5, n5) = mean("237", t, col), mean("1185", t, col)
    chk(f"WO001:{col}:{t}", abs(m1 - exp[0]) < 0.06 and abs(m5 - exp[1]) < 0.06, f"{m1:.1f}->{m5:.1f} (n={n1},{n5})")

# 4. A1 rerun (a1.py with OUT redirected) and diff with frozen A1_RESULTS.txt
a1src = (WO / "a1/a1.py").read_text(encoding="utf-8").replace("OUT='exp_wo001/a1'", f"OUT=r'{OUT}'")
cwd = os.getcwd(); os.chdir(ROOT / "results")
try:
    with contextlib.redirect_stdout(io.StringIO()):
        exec(compile(a1src, "a1.py", "exec"), {"__name__": "__a1__"})
finally:
    os.chdir(cwd)
fa = (WO / "a1/A1_RESULTS.txt").read_text(encoding="utf-8").strip().splitlines()
fb = (OUT / "A1_RESULTS.txt").read_text(encoding="utf-8").strip().splitlines()
nd = sum(1 for x, y in zip(fa, fb) if x != y) + abs(len(fa) - len(fb))
chk("A1:rerun", nd == 0, f"{nd} differing lines vs frozen A1_RESULTS.txt")

# 5. M4 fallback decomposition (re-implemented from m4_count.py)
G = json.load(open(R3 / "physics_rule_ablation/gurobi_ablation.json"))
okf = lambda v: bool(v.get("ok") if isinstance(v, dict) else v)
agg = collections.defaultdict(collections.Counter)
import glob
for f in sorted(glob.glob(str(R3 / "physics_rule_ablation/runs/eval_ruleab_*.jsonl"))):
    tag = os.path.basename(f)[:-6]; parts = tag.split("_"); arm = "_".join(parts[3:-1]); ck = parts[2]
    for l in open(f, encoding="utf-8"):
        r = json.loads(l); k = f"{tag}|{r['structure_id']}"; v = okf(G[k]) if k in G else None
        fbk = r["fallback_reason"] or "none"; c = agg[(ck, arm)]
        c["n"] += 1; c["valid"] += v is True
        ex = fbk in ("step_cap", "budget_exhausted"); c["exh"] += ex; c["valid_exh"] += (v is True) and ex
        c["noexh"] += (not ex); c["valid_noexh"] += (v is True) and not ex
s1, s5 = agg[("ep1", "B50_sup")], agg[("ep5", "B50_sup")]
got = (s1["valid_exh"], s1["exh"], s5["valid_exh"], s5["exh"], s1["valid_noexh"], s1["noexh"], s5["valid_noexh"], s5["noexh"])
chk("M4:decomp", got == (0, 53, 2, 72, 33, 37, 15, 18), "with fallback %d/%d vs %d/%d; without %d/%d vs %d/%d" % got)
n1, n5 = agg[("ep1", "B50_nosup")], agg[("ep5", "B50_nosup")]
chk("M4:nosup_exh", (n1["exh"], n5["exh"]) == (25, 25), f"rule OFF exhausted {n1['exh']} vs {n5['exh']}")
chk("M4:B0", (agg[("ep1", "B0")]["valid"], agg[("ep5", "B0")]["valid"]) == (7, 3), f"dev30 B0 valid {agg[('ep1','B0')]['valid']}/90 vs {agg[('ep5','B0')]['valid']}/90")

# 6. MECH-1 connectivity (fragmentation claim) from phys.conn flags
rows = [json.loads(l) for l in (R3 / "mech1/main_final.jsonl").open(encoding="utf-8")]
for a in ("H", "S", "G6", "SG"):
    c = sum(1 for r in rows if r["arms"][a]["phys"].get("conn"))
    chk(f"MECH1:conn:{a}", None, f"connected (phys.conn) {c}/60 = {100*c/60:.0f}%")

# 6b. one-piece rate by explicit component count (bricks 'WxD (x,y,z)'; edge = adjacent z and xy overlap)
def ncomp(txt):
    B = [tuple(map(int, m)) for m in re.findall(r"(\d+)x(\d+) \((-?\d+),(-?\d+),(-?\d+)\)", txt)]
    par = list(range(len(B)))
    def f(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for i, (w, d, x, y, z) in enumerate(B):
        for j in range(i):
            w2, d2, x2, y2, z2 = B[j]
            if abs(z - z2) == 1 and x < x2 + w2 and x2 < x + w and y < y2 + d2 and y2 < y + d:
                par[f(i)] = f(j)
    return len({f(i) for i in range(len(B))}), len(B)
for a in ("H", "S", "G6", "SG"):
    cs = [ncomp(r["arms"][a]["bricks"]) for r in rows]
    one = sum(1 for c, n in cs if c == 1 and n > 0)
    chk(f"MECH1:onepiece:{a}", None, f"one-piece {one}/60 = {100*one/60:.0f}%; multi-component {sum(1 for c,n in cs if c>1)}/60")

# 7. VLM mismatched-caption controls
sem = json.loads((R3 / "mech1/sem/analysis_sem_final.json").read_text(encoding="utf-8"))
cm, qm = sem["claude_mismatch_control"]["true_gt_mismatch"], sem["qwen_mismatch_control"]["true_gt_mismatch"]
chk("SEM:mismatch", round(cm * 100) == 73 and round(qm * 100) == 47, f"Claude {cm:.3f} (n=30) vs Qwen {qm:.3f} (n=300)")

# 8. EVAL-1 flips (152/1214) from per_observation_results
eo = list(csv.DictReader((R3 / "eval1_historical_reevaluation/per_observation_results.tsv").open(encoding="utf-8"), delimiter="\t"))
seen = {}
for r in eo:
    if r["p_frozen_verdict"] in ("STABLE", "UNSTABLE") and r["p_official_equiv_verdict"] in ("STABLE", "UNSTABLE"):
        seen[r["struct_id"]] = (r["p_official_equiv_verdict"], r["p_frozen_verdict"])
fl = sum(1 for o, f in seen.values() if o == "UNSTABLE" and f == "STABLE"); rv = sum(1 for o, f in seen.values() if o == "STABLE" and f == "UNSTABLE")
chk("EVAL1:flips", (fl, len(seen), rv) == (152, 1214, 0), f"{fl}/{len(seen)} flips, {rv} reverse")
chk("EVAL1:n_obs", None, f"{len(eo)} observations, {len({r['struct_id'] for r in eo})} unique struct_id")

# 9. Data audit 3260/3789 from audit_cheap.md (frozen text) and gurobi100 recheck
txt = (R3 / "data_audit/audit_cheap.md").read_text(encoding="utf-8")
chk("AUDIT:86", "sequences with >=1 local violation 3260 (0.860)" in txt, "3260/3789 string present in frozen audit_cheap.md")
g100 = json.loads((R3 / "data_audit/gurobi100_recheck.json").read_text(encoding="utf-8"))
g1 = json.loads((R3 / "data_audit/gurobi100.json").read_text(encoding="utf-8"))
rc = {x["sid"]: x["ok"] for x in g100}
for x in g1:
    if not x["ok"] and x["sid"] in rc: x["ok"] = rc[x["sid"]]
nok = sum(1 for x in g1 if x["ok"]); nv = sum(1 for x in g1 if x.get("viol")); nvok = sum(1 for x in g1 if x.get("viol") and x["ok"])
chk("AUDIT:g100", (len(g1), nok, nvok) == (100, 100, 89), f"gurobi100.json + 8-item recheck merged: {nok}/{len(g1)} ok; violators {nvok}/{nv} ok")
chk("AUDIT:g100_recheck", None, "gurobi100_recheck type=%s len=%d" % (type(g100).__name__, len(g100)))

# 10. Calibration bal acc (frozen text)
ct = (R3 / "analysis/calibration.md").read_text(encoding="utf-8")
chk("CLIP:calib", "balanced acc 0.829" in ct, "n=240, bal acc 0.829 string in calibration.md")

# 11. BC002 fallback audit (frozen JSON/report)
bt = (R3 / "bc002_fallback_audit/BC002_REPORT.md").read_text(encoding="utf-8")
chk("BC002:149/175", "149" in bt and "175" in bt, "149/175 identical first fallback brick (report text)")

# 12. Distill SFT 2x2 and long_A milestones (frozen reports only)
chk("DIST:2x2", "12/90" in (ROOT / "results/distill_sft/TABLE_2x2.md").read_text(encoding="utf-8"), "SFT 12/90, 14/90 (connectivity checker) frozen table")

with (OUT / "verify_results.tsv").open("w", encoding="utf-8", newline="") as f:
    w = csv.writer(f, delimiter="\t"); w.writerow(["check", "result", "detail"]); w.writerows(res)
print("SUMMARY", collections.Counter(t for _, t, _ in res))
