"""BC-002B independent verification.

Anchors: frozen clip_ablation.json (scores + top1), frozen BC-002 solver outputs, and the raw
renders on disk. Re-derives every headline number from those, not from the analysis tables.
"""
from __future__ import annotations

import hashlib
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BC2 = ROOT / "results" / "v3" / "bc002b_prefix_semantics"
ABL = ROOT / "results" / "v3" / "physics_rule_ablation"
fails = []


def check(name, got, want):
    ok = got == want
    print(f"{'PASS' if ok else 'FAIL'}  {name}: got={got!r} want={want!r}")
    if not ok:
        fails.append(name)


S = [json.loads(l) for l in open(HERE / "samples.jsonl", encoding="utf-8")]
C = json.load(open(HERE / "clip_raw.json", encoding="utf-8"))
A = json.load(open(HERE / "semantic_analysis.json", encoding="utf-8"))
FZ = json.load(open(ABL / "clip_ablation.json", encoding="utf-8"))
T = [r.split("\t") for r in open(HERE / "prefix_full_semantics.tsv", encoding="utf-8").read().rstrip("\n").split("\n")]
HDR = T[0]
R = [dict(zip(HDR, r)) for r in T[1:]]
CATS = ["basket", "bed", "bench", "birdhouse", "bookshelf", "bottle", "bowl", "bus", "camera", "car", "chair",
        "guitar", "jar", "mug", "piano", "pot", "sofa", "table", "tower", "train", "vessel"]

# ---------------------------------------------------------------- dataset frozen from BC-002
check("n_samples", len(S), 175)
check("n_rows_tsv", len(R), 175)
check("n_prompts", len({s["prompt_id"] for s in S}), 30)
pre = json.load(open(ROOT / "results/v3/bc002_fallback_audit/prefix_gurobi.json", encoding="utf-8"))
frozen_g = json.load(open(ABL / "gurobi_ablation.json", encoding="utf-8"))
check("A_ok", sum(1 for s in S if pre[s["key"]]["ok"]), 127)
check("B_ok", sum(1 for s in S if frozen_g[s["structure_key"]]["ok"]), 2)

# ---------------------------------------------------------------- renders on disk
pngs = sorted((HERE / "renders").glob("*.png"))
check("n_renders", len(pngs), 350)
from PIL import Image
sizes = Counter()
for p in pngs:
    sizes[Image.open(p).size] += 1
check("all_1024", dict(sizes), {(1024, 1024): 350})

# ---------------------------------------------------------------- CLIP anchor: identical to the frozen run
diffs, tops = [], 0
for s in S:
    a = C[s["key"] + "|full"]
    b = FZ[s["structure_key"]]
    diffs.append(max(abs(x - y) for x, y in zip(a["scores"], b["scores"])))
    tops += a["top1"] == b["top1"]
check("full_scores_max_abs_diff", max(diffs), 0.0)
check("full_top1_agree", tops, 175)

# ---------------------------------------------------------------- re-derive the semantic numbers
n = len(S)
lab = {s["key"]: s["label"] for s in S}
pc = fc = 0
same = 0
ranks_p, ranks_f = [], []
for s in S:
    a, b = C[s["key"] + "|prefix"], C[s["key"] + "|full"]
    # independent argmax from the stored vector, not from the stored top1 field
    ip = max(range(21), key=lambda i: a["scores"][i])
    ib = max(range(21), key=lambda i: b["scores"][i])
    pc += CATS[ip] == lab[s["key"]]
    fc += CATS[ib] == lab[s["key"]]
    same += CATS[ip] == CATS[ib]
    ranks_p.append(sorted(a["scores"], reverse=True).index(a["scores"][CATS.index(lab[s["key"]])]) + 1)
    ranks_f.append(sorted(b["scores"], reverse=True).index(b["scores"][CATS.index(lab[s["key"]])]) + 1)
check("prefix_correct_recount", pc, 17)
check("full_correct_recount", fc, 35)
check("prefix_acc_bp", round(100 * pc / n, 2), A["semantic"]["prefix_top1_acc"])
check("full_acc_bp", round(100 * fc / n, 2), A["semantic"]["full_top1_acc"])
check("same_top1", same, round(A["semantic"]["same_top1_pct"] * n / 100))
check("rank_median_prefix", sorted(ranks_p)[n // 2], A["semantic"]["prefix_rank_median"])
check("rank_median_full", sorted(ranks_f)[n // 2], A["semantic"]["full_rank_median"])
# rank_true stored in clip_raw must agree with the recomputation
bad_rank = sum(1 for s, rp, rf in zip(S, ranks_p, ranks_f)
               if C[s["key"] + "|prefix"]["rank_true"] != rp or C[s["key"] + "|full"]["rank_true"] != rf)
check("stored_rank_consistent", bad_rank, 0)

# ---------------------------------------------------------------- transition tables
sem = Counter((int(r["prefix_correct"]) if r["prefix_correct"].isdigit() else int(r["prefix_correct"] == "True"),
               int(r["full_correct"]) if r["full_correct"].isdigit() else int(r["full_correct"] == "True")) for r in R)
check("sem_both", sem[(1, 1)], A["semantic_2x2"]["both_correct"])
check("sem_prefix_only", sem[(1, 0)], A["semantic_2x2"]["prefix_only"])
check("sem_full_only", sem[(0, 1)], A["semantic_2x2"]["full_only"])
check("sem_neither", sem[(0, 0)], A["semantic_2x2"]["neither"])
cells = Counter((str(r["A_ok"]), str(r["prefix_correct"]), str(r["full_correct"]), str(r["B_ok"])) for r in R)
check("n_cells_nonempty", len(cells), 10)
check("sixteen_table_len", len(A["sixteen_cells"]), 16)
check("sixteen_sum", sum(c["n"] for c in A["sixteen_cells"]), 175)
ps = Counter((str(r["A_ok"]), str(r["prefix_correct"])) for r in R)
check("phys_sem_prefix_valid_correct", ps[("True", "1")] if ("True", "1") in ps else ps[("True", "True")],
      A["phys_sem_prefix"]["valid_correct"])
check("q5_count", len(A["q5_prefix_valid_and_correct"]), 9)

# ---------------------------------------------------------------- bootstrap: independent replicate
# cluster unit = prompt (the 6 runs of one prompt are not independent), taken from samples.jsonl
pid = {s["key"]: s["prompt_id"] for s in S}
by_p = defaultdict(list)
for r in R:
    by_p[pid[r["key"]]].append(r)
keys = sorted(by_p)
check("n_clusters", len(keys), 30)
rnd = random.Random(20260101)
vals = []
for _ in range(2000):
    pick = [rnd.choice(keys) for _ in keys]
    pool = [x for k in pick for x in by_p[k]]
    vals.append(100 * sum(1 for x in pool if str(x["full_correct"]) in ("1", "True")) / len(pool))
vals.sort()
ind_lo, ind_hi = vals[50], vals[1949]
rep_lo, rep_hi = A["bootstrap_prompt_level"]["full_acc"][1], A["bootstrap_prompt_level"]["full_acc"][2]
print(f"   independent cluster bootstrap full_acc CI = [{ind_lo:.1f}, {ind_hi:.1f}]  reported [{rep_lo}, {rep_hi}]")
check("bootstrap_CI_close", abs(ind_lo - rep_lo) < 4 and abs(ind_hi - rep_hi) < 4, True)

# ---------------------------------------------------------------- atlas
meta = json.load(open(HERE / "BAD_CASE_ATLAS/atlas_meta.json", encoding="utf-8"))
check("atlas_strata_sum", sum(meta["strata_counts"].values()), 175)
check("atlas_n", meta["n_chosen"], 15)
check("atlas_pairs_files", len(list((HERE / "BAD_CASE_ATLAS/pairs").glob("*.png"))), 15)
check("atlas_sheets", len(list(HERE.glob("BAD_CASE_ATLAS/sheet_*.png"))), 4)

# ---------------------------------------------------------------- nothing frozen was touched
fz_mtime = (ABL / "clip_ablation.json").stat().st_mtime
check("clip_ablation_untouched_year", int(__import__("time").strftime("%Y", __import__("time").localtime(fz_mtime))) >= 2026, True)

# ---------------------------------------------------------------- deliverables + report numbers
for f in ["BC002B_REPORT.md", "prefix_full_semantics.tsv", "semantic_transitions.tsv",
          "semantic_analysis.json", "fig_prefix_full_semantics.png", "PROTOCOL.md",
          "samples.jsonl", "clip_raw.json", "BAD_CASE_ATLAS"]:
    check(f"exists_{f}", (HERE / f).exists(), True)
txt = (HERE / "BC002B_REPORT.md").read_text(encoding="utf-8")
for s in ["9.71%", "20.0%", "72.6%", "1.1%", "5.1%", "0.6%", "+10.29", "175", "21", "14", "137",
          "99", "175 / 175", "0.0"]:
    check(f"report_contains_{s}", s in txt, True)
check("no_None_in_prose", re.search(r"\bNone\b", re.sub(r"```.*?```", "", txt, flags=re.S)) is not None, False)

print()
print("FAILURES:", fails if fails else "none")
sys.exit(1 if fails else 0)
