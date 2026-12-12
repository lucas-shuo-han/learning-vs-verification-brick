"""BC-003 Task 1: frozen stratified sample of 20 pairs from the 175 BC-002B pairs.

Rule (fixed before looking at anything):
  stratum = (prefix physically valid, prefix semantic correct, full semantic correct)
  quota   = {111:3, 110:2, 101:3, 100:3, 011:3, 010:1, 001:2, 000:3}  (total 20)
  order   = sha256("bc003-blind-review/" + key) ascending
  pick    = walk that order, preferring samples whose prompt is not used yet; if a stratum cannot
            fill its quota with fresh prompts, take the remaining ones and record the repeats.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
BC2B = HERE.parent / "bc002b_prefix_semantics"

SEED = "bc003-blind-review"
QUOTA = {(1, 1, 1): 3, (1, 1, 0): 2, (1, 0, 1): 3, (1, 0, 0): 3,
         (0, 1, 1): 3, (0, 1, 0): 1, (0, 0, 1): 2, (0, 0, 0): 3}

S = {json.loads(l)["key"]: json.loads(l) for l in open(BC2B / "samples.jsonl", encoding="utf-8")}
T = [l.rstrip("\n").split("\t") for l in open(BC2B / "prefix_full_semantics.tsv", encoding="utf-8")]
HDR = T[0]
ROWS = {dict(zip(HDR, r))["key"]: dict(zip(HDR, r)) for r in T[1:]}


def iv(x):
    return 1 if str(x).lower() in ("1", "true") else 0


h = lambda k: hashlib.sha256((SEED + "/" + k).encode()).hexdigest()

strata = defaultdict(list)
EXCLUDED_RENDER_IDENTICAL = []
for k, r in ROWS.items():
    pa = BC2B / "renders" / f"{k.replace('|', '__')}__prefix.png"
    pb = BC2B / "renders" / f"{k.replace('|', '__')}__full.png"
    if hashlib.sha256(pa.read_bytes()).hexdigest() == hashlib.sha256(pb.read_bytes()).hexdigest():
        # AMENDMENT 1: an identical pair is not a valid forced-choice item and leaks that fact.
        # The criterion is render identity, which is independent of any physics or CLIP outcome.
        EXCLUDED_RENDER_IDENTICAL.append(k)
        continue
    strata[(iv(r["A_ok"]), iv(r["prefix_correct"]), iv(r["full_correct"]))].append(k)

chosen, used_prompts, repeats = [], set(), []
for st in sorted(QUOTA, reverse=True):
    need = QUOTA[st]
    order = sorted(strata.get(st, []), key=h)
    fresh = [k for k in order if S[k]["prompt_id"] not in used_prompts]
    take = fresh[:need]
    if len(take) < need:
        rest = [k for k in order if k not in take]
        take += rest[:need - len(take)]
        repeats += [{"stratum": list(st), "key": k, "prompt": S[k]["prompt_id"]} for k in take[len(fresh):]]
    for k in take:
        chosen.append({"stratum": list(st), "key": k})
        used_prompts.add(S[k]["prompt_id"])

assert len(chosen) == 20, len(chosen)

# A/B side assignment: deterministic per key, balanced to 10/10 overall
keys_sorted = sorted([c["key"] for c in chosen], key=lambda k: h("side/" + k))
first10 = set(keys_sorted[:10])
for c in chosen:
    c["side_A"], c["side_B"] = ("full", "prefix") if c["key"] in first10 else ("prefix", "full")
bal = Counter(c["side_A"] for c in chosen)

manifest = {
    "seed": SEED,
    "rule": "stratum=(prefix_phys, prefix_sem, full_sem); quota as QUOTA; sha256 order; prefer unseen prompt",
    "amendment_1": {
        "what": "pairs whose prefix and full PNG are byte-identical are excluded from the sampling frame",
        "why": "an identical pair is not a valid forced-choice item and leaks its own identity",
        "criterion": "render identity only; independent of physics verdicts and CLIP scores",
        "n_excluded": len(EXCLUDED_RENDER_IDENTICAL),
        "excluded_keys": EXCLUDED_RENDER_IDENTICAL,
        "frame_size_after": len(ROWS) - len(EXCLUDED_RENDER_IDENTICAL),
    },
    "quota": {str(list(k)): v for k, v in QUOTA.items()},
    "stratum_available": {str(list(k)): len(v) for k, v in sorted(strata.items())},
    "picked": chosen,
    "n_prompts_used": len(used_prompts),
    "prompt_repeats": repeats,
    "side_balance": dict(bal),
    "n_distinct_prompts": len({S[c["key"]]["prompt_id"] for c in chosen}),
}
json.dump(manifest, open(HERE / "sample_manifest.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# blind key: everything the reviewer must NOT see
key = {}
for i, c in enumerate(chosen, 1):
    k = c["key"]
    r = ROWS[k]
    key[f"P{i:02d}"] = {
        "pair": f"P{i:02d}", "key": k, "stratum": c["stratum"],
        "prompt": S[k]["caption"], "true_label": r["label"],
        "side_A": c["side_A"], "side_B": c["side_B"],
        "prefix_physics": "valid" if iv(r["A_ok"]) else f"invalid ({r['A_fail']})",
        "full_physics": "valid" if iv(r["B_ok"]) else f"invalid ({r['B_fail']})",
        "prefix_top1": r["prefix_top1"], "prefix_rank": int(r["prefix_rank"]),
        "prefix_margin": float(r["prefix_margin"]),
        "full_top1": r["full_top1"], "full_rank": int(r["full_rank"]),
        "full_margin": float(r["full_margin"]),
        "prefix_n": int(r["prefix_n"]), "suffix_n": int(r["suffix_n"]),
        "ckpt": r["ckpt"], "seed": r["seed"],
    }
json.dump({"seed": SEED, "note": "DO NOT send this file with the review sheets", "pairs": key},
          open(HERE / "blind_key.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print(json.dumps({k: manifest[k] for k in ("n_distinct_prompts", "side_balance", "prompt_repeats")},
                 ensure_ascii=False, indent=1))
print("picked:", [(c["stratum"], S[c["key"]]["label"]) for c in chosen])
