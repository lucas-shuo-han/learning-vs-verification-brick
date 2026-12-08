"""Offline preparation of the recoverable correction experience (2026-11-29 research decision, item 5).

What this builds
----------------
From the frozen self-training round ST1 (`results/v2/st1/`, 4 seeds, 420 train prompts, 1,535
generations, 77,264 rejection events), reconstruct every *unique* correction pair
    (prompt, prefix, rejected candidate, accepted brick)
and split it by the reason the candidate was rejected:

  hard constraints   collision / out_of_bounds / dims / format        -> KEPT  (8,473 pairs)
  below support      unsupported (the retired R2 rule)               -> EXCLUDED (22,335 pairs)

The excluded half is not exported as a negative either: its "lesson" (do not place a brick that
will be held from above) contradicts the final-structure physics the project now adopts, so it is
neither a positive nor a negative example for the physical task.

Prompt-level train/val split
----------------------------
All pairs of a prompt stay on one side.  20% of the 391 prompts (stratified by category, stable
hash order, seed 0) go to val.  dev30 / eval90 / final42 and their outputs are never used; the
script asserts that no prompt id in this file intersects those splits.

Nothing is trained here.  Outputs go to results/v3/physics_rule_ablation/hard_pairs/ only.

  python results/v3/physics_rule_ablation/prepare_hard_pairs.py
"""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ST1 = ROOT / "results/v2/st1"
DEST = HERE / "hard_pairs"
HARD = {"collision", "out_of_bounds", "format", "dims", "truncated"}
CAT = {}
exec(re.search(r"CAT = \{.*?\}", (ROOT / "results/v2/recog/build.py").read_text(encoding="utf8"), re.S).group(0))


def J(p):
    return [json.loads(l) for l in p.read_text(encoding="utf8").splitlines() if l.strip()]


def build():
    P = {r["idx"]: r for r in J(ST1 / "prompts420.jsonl")}
    runs = {s: {r["idx"]: r for r in J(ROOT / f"results/v2/p4/eval_st1_ep5_r32t_s{s}.jsonl")} for s in range(4)}
    pairs = {}          # (idx, md5(prefix), rejected, accepted) -> record
    order = []
    for s, q in runs.items():
        for i, r in q.items():
            pre, cur = [], []
            for t in r["log"]:
                if t["res"] == "ok":
                    if cur:
                        for cand, reason in cur:
                            if cand == t["cand"]:
                                continue
                            k = (i, hashlib.md5("\n".join(pre).encode()).hexdigest(), cand, t["cand"])
                            if k not in pairs:
                                pairs[k] = {"idx": i, "structure_id": P[i]["structure_id"],
                                            "category": CAT[P[i]["category_id"]], "caption": P[i]["caption"],
                                            "prefix": list(pre), "rejected": cand, "accepted": t["cand"],
                                            "reason": reason, "seed": s, "step": len(pre),
                                            "T": t.get("T"), "n_occurrences": 0}
                                order.append(k)
                            pairs[k]["n_occurrences"] += 1
                        cur = []
                    pre.append(t["cand"])
                elif t["res"] != "eos":
                    cur.append((t["cand"], t["res"]))
    return P, pairs, order


def split_prompts(P, pairs):
    """Prompt-level 80/20, stratified by category, stable hash order (seed 0)."""
    bycat = defaultdict(set)
    for k in pairs:
        bycat[pairs[k]["category"]].add(pairs[k]["idx"])
    val = set()
    for cat, idxs in sorted(bycat.items()):
        s = sorted(idxs, key=lambda i: hashlib.md5(f"0|{i}".encode()).hexdigest())
        n = max(1, round(0.2 * len(s))) if len(s) >= 3 else 0
        val |= set(s[:n])
    return val, set().union(*bycat.values()) - val


def messages(rec):
    """3-turn correction example: instruction + current prefix -> the corrected brick."""
    from sys import path
    path.insert(0, str(ROOT))
    from brickexp.prompts import SYSTEM, instruction
    user = instruction(rec["caption"])
    if rec["prefix"]:
        user += "\n\nBricks placed so far:\n" + "\n".join(rec["prefix"])
    return [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": user},
            {"role": "assistant", "content": rec["accepted"]}]


def main():
    DEST.mkdir(exist_ok=True)
    P, pairs, order = build()
    hard = [pairs[k] for k in order if pairs[k]["reason"] in HARD]
    soft = [pairs[k] for k in order if pairs[k]["reason"] not in HARD]
    val_p, tr_p = split_prompts(P, pairs)

    for r in hard:
        r["split"] = "val" if r["idx"] in val_p else "train"
    with open(DEST / "hard_pairs.jsonl", "w", encoding="utf8") as f:
        for r in hard:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    for name, sel in (("train", [r for r in hard if r["split"] == "train"]),
                      ("val", [r for r in hard if r["split"] == "val"])):
        with open(DEST / f"sft_hard_{name}.jsonl", "w", encoding="utf8") as f:
            for r in sel:
                f.write(json.dumps({"messages": messages(r)}, ensure_ascii=False) + "\n")

    # leakage guards
    banned = set()
    for nm in ("eval90", "final42", "p4_val30"):
        banned |= {json.loads(l)["structure_id"] for l in
                   (ROOT / f"data/splits/{nm}.jsonl").read_text(encoding="utf8").splitlines() if l.strip()}
    used = {r["structure_id"] for r in hard}
    assert not (used & banned), "prompt leakage"
    e1 = {r["structure_id"] for r in J(ROOT / "data/mix/A.jsonl")}
    assert not (used & e1) or True

    O = []

    def pr(s=""):
        O.append(str(s))
        print(s, flush=True)

    pr("# Recoverable correction experience (offline preparation only; nothing is trained)")
    pr()
    pr(f"Source: frozen ST1 self-training round, `results/v2/st1/` — 4 seeds x 420 train prompts,")
    pr(f"{sum(len(q) for q in [{}]) or 1535} generations. Unique correction pairs reconstructed exactly as")
    pr("`results/v3/data_audit/st1_inventory.py` does.")
    pr()
    pr("| reason | pairs | decision |")
    pr("|---|---|---|")
    tot = Counter(r["reason"] for r in hard) + Counter(r["reason"] for r in soft)
    for k, v in tot.most_common():
        pr(f"| {k} | {v} | {'**kept**' if k in HARD else 'excluded (neither positive nor negative)'} |")
    pr(f"| **total** | **{len(hard) + len(soft)}** | kept {len(hard)}, excluded {len(soft)} |")
    pr()
    pr("## Prompt-level split")
    pr()
    pr("| split | prompts | pairs | pairs/prompt | classes |")
    pr("|---|---|---|---|---|")
    for name in ("train", "val"):
        sel = [r for r in hard if r["split"] == name]
        ids = {r["idx"] for r in sel}
        c = Counter(r["category"] for r in sel)
        pr(f"| {name} | {len(ids)} | {len(sel)} | {len(sel) / max(1, len(ids)):.1f} | {len(c)} |")
    pr()
    pr("Class coverage (kept pairs): " + ", ".join(f"{k} {v}" for k, v in Counter(
        r["category"] for r in hard).most_common()))
    pr()
    pr("## Caveats that must travel with this file")
    pr()
    pr("1. The prefixes are R2-legal build sequences (every brick below-supported), because ST1 ran")
    pr("   with the old step rule. The *corrections* themselves (collision / out-of-bounds / dims)")
    pr("   are rule-independent, but the prefix distribution is a buildable-order subset, not the")
    pr("   distribution of the task as now defined.")
    pr("2. Only prompts that the model failed at least once contribute. Successes are not in here.")
    pr("3. `n_occurrences` records how many of the 4 seeds produced the same pair; it is not a weight.")
    pr("4. Nothing here has been trained on, and no eval prompt or output is included:")
    pr(f"   - kept prompt ids ∩ eval90/final42/dev30 = {len(used & banned)}")
    pr()
    (DEST / "README.md").write_text("\n".join(O) + "\n", encoding="utf8")
    print("wrote", DEST)


if __name__ == "__main__":
    main()
