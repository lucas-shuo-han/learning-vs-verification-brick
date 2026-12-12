# -*- coding: utf-8 -*-
"""S10: decode P01-P09 against blind_key.json and attach the mechanism facts.

Outputs (both in the BC-003 folder, NOT sent to anyone):
  HUMAN_OBSERVATIONS.tsv   -- the human's words verbatim, nothing added, one row per pair
  BC003_OBSERVED_DECODED.tsv -- same rows + decoded ground truth + trajectory facts

Rules honoured here:
  * a field the human did not answer stays empty / "not_answered" -- never inferred into a value;
  * "两侧均不像" is recorded as `both_fail`, not as a preference or a tie in quality.
"""
import json, os, csv, sys

ROOT = (__import__("os").environ.get("BRICK_ROOT", __import__("os").getcwd()) + "")
BC3 = os.path.join(ROOT, r"results\v3\bc003_blind_semantic")
DIAG = os.path.join(BC3, "diag")
BK = json.load(open(os.path.join(BC3, "blind_key.json"), encoding="utf-8"))["pairs"]
TRAJ = json.load(open(os.path.join(DIAG, "traj.json"), encoding="utf-8"))

# The human's notes, exactly as relayed. Nothing reworded, nothing supplemented.
NOTES = {
    "P01": "两侧基本相似，造型均不理想，但大体可以辨认。结构非实心，观感奇怪。",
    "P02": "只有 B 符合描述，A 缺失桌面。",
    "P03": "B 明显优于 A，A 缺失关键结构。",
    "P04": "两侧均不像罐子；题目描述过于抽象，存在很大的主观解释空间。",
    "P05": "两侧均无法辨认为塔。",
    "P06": "只有 A 可以辨认，B 基本无法辨认。",
    "P07": "B 勉强可以辨认为汽车，A 无法辨认且只有一个轮子。",
    "P08": "B 存在明显问题，但未完成逐项标注。",
    "P09": "两侧均不像巴士，人工评审者认为题目设计本身存在问题，不能简单归因于结构缺失。",
}
# Reading of the notes, kept deliberately coarse. `pref_side` is only filled when the
# note names a side; `verdict` distinguishes "one side better" from "neither works".
VERDICT = {
    "P01": ("tie_both_mediocre", None),
    "P02": ("one_side_better", "B"),
    "P03": ("one_side_better", "B"),
    "P04": ("both_fail", None),
    "P05": ("both_fail", None),
    "P06": ("one_side_better", "A"),
    "P07": ("one_side_better", "B"),
    "P08": ("not_answered", None),
    "P09": ("both_fail", None),
}

# verbatim-only file
with open(os.path.join(BC3, "HUMAN_OBSERVATIONS.tsv"), "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f, delimiter="\t")
    w.writerow(["pair", "human_note_verbatim_zh", "reviewed", "source"])
    for pid in sorted(NOTES):
        w.writerow([pid, NOTES[pid], "yes", "Research Lead, 2026-11-30 relay, BC-003 stop decision"])

rows = []
for pid in sorted(NOTES):
    b = BK[pid]
    t = TRAJ[pid]
    verdict, pref = VERDICT[pid]
    a_is, b_is = b["side_A"], b["side_B"]
    phys = {"prefix": b["prefix_physics"], "full": b["full_physics"]}
    bricks = {"prefix": b["prefix_n"], "full": b["prefix_n"] + b["suffix_n"]}
    if pref:
        pref_struct = a_is if pref == "A" else b_is
        pref_bricks = bricks[pref_struct]
        pref_phys = phys[pref_struct]
    else:
        pref_struct, pref_bricks, pref_phys = "", "", ""
    rows.append({
        "pair": pid,
        "human_note_verbatim_zh": NOTES[pid],
        "human_verdict": verdict,
        "human_preferred_side": pref or "",
        "human_preferred_structure": pref_struct,
        "human_preferred_bricks": pref_bricks,
        "human_preferred_physics": pref_phys,
        "prompt": b["prompt"],
        "true_label": b["true_label"],
        "stratum_prefix_valid_sem_full_sem": "".join(str(x) for x in b["stratum"]),
        "side_A": f"{a_is} ({phys[a_is]}, {bricks[a_is]} bricks)",
        "side_B": f"{b_is} ({phys[b_is]}, {bricks[b_is]} bricks)",
        "A_top1_rank": f"{b['prefix_top1'] if a_is=='prefix' else b['full_top1']}/"
                       f"{b['prefix_rank'] if a_is=='prefix' else b['full_rank']}",
        "B_top1_rank": f"{b['prefix_top1'] if b_is=='prefix' else b['full_top1']}/"
                       f"{b['prefix_rank'] if b_is=='prefix' else b['full_rank']}",
        "stop_reason": t["stop_reason"],
        "terminal_reasons": ";".join(f"{k}:{v}" for k, v in t["term_hist"].items()),
        "terminal_tries": t["n_term_tries"],
        "distinct_terminal_candidates": len({r["cand"] for r in t["term_rows"]}),
        "legal_one_level_shift_available": f"{t['cf']['any_shift_ok']}/{t['cf']['n']}",
        "prefix_bricks": b["prefix_n"],
        "reference_bricks": t["ref_n_bricks"],
        "prefix_over_reference": round(b["prefix_n"] / t["ref_n_bricks"], 3) if t["ref_n_bricks"] else "",
    })

cols = list(rows[0])
out = os.path.join(BC3, "BC003_OBSERVED_DECODED.tsv")
with open(out, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols, delimiter="\t")
    w.writeheader()
    for r in rows:
        w.writerow(r)
print("wrote", out, len(rows), "rows")
print("wrote", os.path.join(BC3, "HUMAN_OBSERVATIONS.tsv"))

import collections
print("\nverdict counts:", dict(collections.Counter(r["human_verdict"] for r in rows)))
print("preferred structure counts:", dict(collections.Counter(r["human_preferred_structure"] for r in rows)))
print("all 9 prefix-physics-valid:", all(BK[p]["prefix_physics"] == "valid" for p in NOTES))
print("preferred-side physics:", dict(collections.Counter(r["human_preferred_physics"] for r in rows)))
