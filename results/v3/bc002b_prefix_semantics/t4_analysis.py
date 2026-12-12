"""BC-002B Task 4: joint physics x semantics, transitions, prompt-level bootstrap."""
from __future__ import annotations

import json
import random
import statistics as st
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent

S = [json.loads(l) for l in open(HERE / "samples.jsonl", encoding="utf-8")]
C = json.load(open(HERE / "clip_raw.json", encoding="utf-8"))
CATS = ["basket", "bed", "bench", "birdhouse", "bookshelf", "bottle", "bowl", "bus", "camera", "car", "chair",
        "guitar", "jar", "mug", "piano", "pot", "sofa", "table", "tower", "train", "vessel"]

rows = []
for s in S:
    a = C[s["key"] + "|prefix"]
    b = C[s["key"] + "|full"]
    rows.append({**{k: s[k] for k in ("key", "tag", "ckpt", "cond", "seed", "idx", "label", "caption",
                                      "prompt_id", "prefix_n", "suffix_n", "A_ok", "B_ok", "S_ok",
                                      "A_fail", "B_fail")},
                 "prefix_top1": a["top1"], "prefix_rank": a["rank_true"], "prefix_margin": a["margin"],
                 "full_top1": b["top1"], "full_rank": b["rank_true"], "full_margin": b["margin"],
                 "prefix_correct": int(a["top1"] == s["label"]), "full_correct": int(b["top1"] == s["label"]),
                 "same_top1": int(a["top1"] == b["top1"])})

COLS = ["key", "ckpt", "cond", "seed", "idx", "label", "caption", "prefix_n", "suffix_n",
        "A_ok", "B_ok", "S_ok", "A_fail", "B_fail",
        "prefix_top1", "prefix_rank", "prefix_margin", "prefix_correct",
        "full_top1", "full_rank", "full_margin", "full_correct", "same_top1"]
with open(HERE / "prefix_full_semantics.tsv", "w", encoding="utf-8", newline="") as fh:
    fh.write("\t".join(COLS) + "\n")
    for d in rows:
        fh.write("\t".join(str(d[c]) for c in COLS) + "\n")

n = len(rows)
out = {"n_samples": n, "n_prompts": len({r["prompt_id"] for r in rows})}

# ---------------------------------------------------------------- headline rates
out["semantic"] = {
    "prefix_top1_acc": round(100 * sum(r["prefix_correct"] for r in rows) / n, 2),
    "full_top1_acc": round(100 * sum(r["full_correct"] for r in rows) / n, 2),
    "prefix_rank_median": st.median([r["prefix_rank"] for r in rows]),
    "full_rank_median": st.median([r["full_rank"] for r in rows]),
    "prefix_rank_mean": round(sum(r["prefix_rank"] for r in rows) / n, 2),
    "full_rank_mean": round(sum(r["full_rank"] for r in rows) / n, 2),
    "prefix_rank_le3": sum(1 for r in rows if r["prefix_rank"] <= 3),
    "full_rank_le3": sum(1 for r in rows if r["full_rank"] <= 3),
    "prefix_margin_mean": round(sum(r["prefix_margin"] for r in rows) / n, 4),
    "full_margin_mean": round(sum(r["full_margin"] for r in rows) / n, 4),
    "prefix_margin_pos": sum(1 for r in rows if r["prefix_margin"] > 0),
    "full_margin_pos": sum(1 for r in rows if r["full_margin"] > 0),
    "same_top1_pct": round(100 * sum(r["same_top1"] for r in rows) / n, 2),
    "prefix_top1_hist": dict(Counter(r["prefix_top1"] for r in rows).most_common()),
    "full_top1_hist": dict(Counter(r["full_top1"] for r in rows).most_common()),
    "prefix_rank_hist": {str(k): v for k, v in sorted(Counter(min(r["prefix_rank"], 21) for r in rows).items())},
    "full_rank_hist": {str(k): v for k, v in sorted(Counter(min(r["full_rank"], 21) for r in rows).items())},
}

# ---------------------------------------------------------------- 2x2 semantic transition
sem = Counter((r["prefix_correct"], r["full_correct"]) for r in rows)
out["semantic_2x2"] = {"both_correct": sem[(1, 1)], "prefix_only": sem[(1, 0)],
                       "full_only": sem[(0, 1)], "neither": sem[(0, 0)]}

# ---------------------------------------------------------------- 2x2 physics x semantics, each side
for side, pk in (("prefix", "A_ok"), ("full", "B_ok")):
    c = Counter((int(r[pk]), r[f"{side}_correct"]) for r in rows)
    out[f"phys_sem_{side}"] = {"valid_correct": c[(1, 1)], "valid_wrong": c[(1, 0)],
                               "invalid_correct": c[(0, 1)], "invalid_wrong": c[(0, 0)]}

# ---------------------------------------------------------------- 16 cells: prefix phys, prefix sem, full sem, full phys
cells = Counter((int(r["A_ok"]), r["prefix_correct"], r["full_correct"], int(r["B_ok"])) for r in rows)
out["sixteen_cells"] = [
    {"prefix_phys": a, "prefix_sem": b, "full_sem": c, "full_phys": d, "n": cells[(a, b, c, d)]}
    for a in (1, 0) for b in (1, 0) for c in (1, 0) for d in (1, 0)
]

# ---------------------------------------------------------------- the five answers
out["q1_prefix_keeps_outline"] = {
    "prefix_correct": sum(r["prefix_correct"] for r in rows),
    "prefix_rank_le3": sum(1 for r in rows if r["prefix_rank"] <= 3),
    "prefix_rank_median": st.median([r["prefix_rank"] for r in rows]),
}
out["q2_fallback_adds_semantics"] = {
    "prefix_acc": round(100 * sum(r["prefix_correct"] for r in rows) / n, 2),
    "full_acc": round(100 * sum(r["full_correct"] for r in rows) / n, 2),
    "gained": sem[(0, 1)], "lost": sem[(1, 0)], "kept": sem[(1, 1)], "never": sem[(0, 0)],
}
okg = [r for r in rows if r["full_correct"]] 
out["q2_fallback_adds_semantics"]["full_correct_mean_suffix"] = round(
    sum(r["suffix_n"] for r in okg) / len(okg), 1) if okg else None
out["q2_fallback_adds_semantics"]["full_wrong_mean_suffix"] = round(
    sum(r["suffix_n"] for r in rows if not r["full_correct"]) / max(1, n - len(okg)), 1)
out["q3_fallback_only_adds_bricks"] = {
    "suffix_median": st.median([r["suffix_n"] for r in rows]),
    "prefix_median": st.median([r["prefix_n"] for r in rows]),
    "physics_valid_prefix": sum(r["A_ok"] for r in rows),
    "physics_valid_full": sum(r["B_ok"] for r in rows),
    "both_phys_and_sem_broken": sum(1 for r in rows if r["A_ok"] and not r["B_ok"] and r["full_correct"] == 0),
    "A_valid_and_prefix_correct_and_B_invalid": sum(1 for r in rows if r["A_ok"] and r["prefix_correct"] and not r["B_ok"]),
}
by_lab = defaultdict(lambda: {"n": 0, "p": 0, "f": 0, "len": [], "suflen": []})
for r in rows:
    d = by_lab[r["label"]]
    d["n"] += 1
    d["p"] += r["prefix_correct"]
    d["f"] += r["full_correct"]
    d["len"].append(r["prefix_n"])
    d["suflen"].append(r["suffix_n"])
out["q4_by_category"] = {k: {"n": v["n"], "prefix_correct": v["p"], "full_correct": v["f"],
                             "prefix_acc": round(100 * v["p"] / v["n"], 2),
                             "full_acc": round(100 * v["f"] / v["n"], 2),
                             "delta": round(100 * (v["f"] - v["p"]) / v["n"], 2),
                             "prefix_n_median": st.median(v["len"]),
                             "suffix_n_median": st.median(v["suflen"])}
                          for k, v in sorted(by_lab.items(), key=lambda kv: -kv[1]["n"])}
out["q5_prefix_valid_and_correct"] = [
    {"key": r["key"], "label": r["label"], "caption": r["caption"], "prefix_n": r["prefix_n"],
     "suffix_n": r["suffix_n"], "prefix_top1": r["prefix_top1"], "prefix_rank": r["prefix_rank"],
     "prefix_margin": round(r["prefix_margin"], 4), "full_top1": r["full_top1"],
     "full_rank": r["full_rank"]}
    for r in rows if r["A_ok"] and r["prefix_correct"]]

# ---------------------------------------------------------------- prompt-level cluster bootstrap
def boot(stat, B=2000, seed="bc002b"):
    by_p = defaultdict(list)
    for r in rows:
        by_p[r["prompt_id"]].append(r)
    keys = sorted(by_p)
    rnd = random.Random(int.from_bytes(__import__("hashlib").sha256(seed.encode()).digest()[:8], "big"))
    vals = []
    for _ in range(B):
        pick = [rnd.choice(keys) for _ in keys]
        pool = [r for k in pick for r in by_p[k]]
        vals.append(stat(pool))
    vals.sort()
    return round(vals[int(0.025 * B)], 3), round(vals[int(0.975 * B)], 3)


out["bootstrap_prompt_level"] = {
    "unit": "prompt (30 clusters), 2000 resamples",
    "prefix_acc": [round(100 * sum(r["prefix_correct"] for r in rows) / n, 2),
                   *[round(v * 100, 2) for v in boot(lambda P: sum(x["prefix_correct"] for x in P) / len(P))]],
    "full_acc": [round(100 * sum(r["full_correct"] for r in rows) / n, 2),
                 *[round(v * 100, 2) for v in boot(lambda P: sum(x["full_correct"] for x in P) / len(P))]],
    "delta_acc": [round(100 * (sum(r["full_correct"] for r in rows) - sum(r["prefix_correct"] for r in rows)) / n, 2),
                  *[round(v * 100, 2) for v in boot(lambda P: (sum(x["full_correct"] for x in P)
                                                               - sum(x["prefix_correct"] for x in P)) / len(P))]],
    "prefix_mean_rank": [round(sum(r["prefix_rank"] for r in rows) / n, 2),
                         *[round(v, 2) for v in boot(lambda P: sum(x["prefix_rank"] for x in P) / len(P))]],
    "full_mean_rank": [round(sum(r["full_rank"] for r in rows) / n, 2),
                       *[round(v, 2) for v in boot(lambda P: sum(x["full_rank"] for x in P) / len(P))]],
}

# ---------------------------------------------------------------- transition table for the TSV
TR = []
for name, cnt, dims in (
    ("semantic_2x2", sem, ("prefix_correct", "full_correct")),
    ("phys_sem_prefix", Counter((int(r["A_ok"]), r["prefix_correct"]) for r in rows), ("prefix_phys", "prefix_sem")),
    ("phys_sem_full", Counter((int(r["B_ok"]), r["full_correct"]) for r in rows), ("full_phys", "full_sem")),
    ("semantic_full_phys", Counter((r["prefix_correct"], r["full_correct"], int(r["B_ok"])) for r in rows),
     ("prefix_sem", "full_sem", "full_phys")),
):
    for k, v in sorted(cnt.items(), key=lambda kv: str(kv[0])):
        rec = {"scope": name, "n": v}
        for i, d in enumerate(dims):
            rec[d] = k[i] if isinstance(k, tuple) else k
        TR.append(rec)

with open(HERE / "semantic_transitions.tsv", "w", encoding="utf-8", newline="") as fh:
    cols = ["scope", "prefix_phys", "prefix_sem", "full_sem", "full_phys", "n"]
    fh.write("\t".join(cols) + "\n")
    for rec in TR:
        fh.write("\t".join(str(rec.get(c, "")) for c in cols) + "\n")

json.dump(out, open(HERE / "semantic_analysis.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({k: out[k] for k in ("n_samples", "semantic", "semantic_2x2", "phys_sem_prefix",
                                      "phys_sem_full", "q2_fallback_adds_semantics",
                                      "q3_fallback_only_adds_bricks", "bootstrap_prompt_level")},
                 ensure_ascii=False, indent=1))
print("q5 count:", len(out["q5_prefix_valid_and_correct"]))
