"""BC-001 Task 4: extract usable supervision from the frozen retry logs.

One row per candidate that could be used as a training signal. Sample types are disjoint:

  pos    accepted candidate at a known prefix            -> SFT target / positive
  neg    rejected candidate in a step that later resolved -> negative (pairable with its pos)
  dead   rejected candidate in a step that never resolved -> negative only, no positive at that prefix
  futile candidate re-proposed although it had ALREADY been rejected at the same prefix
         (occ is constant inside a step, so the verdict is identical by construction -> zero information)

No training is run here; this only materialises the table.
"""
from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict

import bc001_lib as L

rows = L.load()
lab = L.label_map()
oc = L.outcome_map()
EV = list(csv.DictReader(open(L.OUT / "unsupported_events.tsv", encoding="utf-8"), delimiter="\t"))
feas = json.load(open(L.OUT / "feasibility_cache.json", encoding="utf-8"))

COLS = ["kind", "ep_id", "tag", "ckpt", "seed", "idx", "label", "caption", "step", "try", "cand",
        "dims", "x", "y", "z", "verdict", "prefix_n", "prefix_sha", "pair_dims", "pair_x", "pair_y",
        "pair_z", "pair_gap", "p_ok", "V", "S", "end_after", "fallback"]
out_rows = []

for r in rows:
    if not r["log"]:
        continue
    sup = "nosup" not in r["_cond"]
    label = lab.get(r["structure_id"], "?")
    o = oc.get((r["_tag"], r["structure_id"]), {})
    acc_cells = [L.cells_of(L.parse(e["cand"])) for e in r["log"] if e["res"] == "ok"]
    eps = L.episodes(r["log"], r["end"], r["fallback_step"], r["fallback_reason"], r["n_free_lines"])
    prefix_of_step = {}
    for ep in eps:
        prefix_of_step.setdefault(ep["step"], None)

    for ep in eps:
        eid = f"{r['_tag']}|{r['idx']}|{ep['step']}"
        # prefix = caption + the first `step` accepted bricks
        bricks = [e["cand"] for e in r["log"] if e["res"] == "ok"][:ep["step"]]
        prefix_txt = r["caption"] + "\n" + "\n".join(bricks)
        psha = L.sha(prefix_txt)
        f = feas.get(eid, {})
        acc = ep["accept"]
        pa = L.parse(acc["cand"]) if acc else None
        seen = set()
        for e in ep["entries"]:
            hw = L.parse(e["cand"])
            gap = ""
            if hw and pa:
                gap = L.gap_between(hw, pa)
            kind = "futile" if e["cand"] in seen else ("neg" if acc else "dead")
            out_rows.append({
                "kind": kind, "ep_id": eid, "tag": r["_tag"], "ckpt": r["_ckpt"], "seed": r["_seed"],
                "idx": r["idx"], "label": label, "caption": r["caption"], "step": ep["step"],
                "try": e["try"], "cand": e["cand"],
                "dims": f"{hw[0]}x{hw[1]}" if hw else "", "x": hw[2] if hw else "", "y": hw[3] if hw else "",
                "z": hw[4] if hw else "", "verdict": e["res"],
                "prefix_n": len(bricks), "prefix_sha": psha,
                "pair_dims": f"{pa[0]}x{pa[1]}" if pa else "", "pair_x": pa[2] if pa else "",
                "pair_y": pa[3] if pa else "", "pair_z": pa[4] if pa else "", "pair_gap": gap,
                "p_ok": round(f.get("p_ok", ""), 6) if f else "",
                "V": o.get("V", ""), "S": o.get("S", ""),
                "end_after": ep["end_reason"] or "", "fallback": r["fallback_reason"] or "",
            })
            seen.add(e["cand"])
        if acc:
            out_rows.append({
                "kind": "pos", "ep_id": eid, "tag": r["_tag"], "ckpt": r["_ckpt"], "seed": r["_seed"],
                "idx": r["idx"], "label": label, "caption": r["caption"], "step": ep["step"],
                "try": acc["try"], "cand": acc["cand"],
                "dims": f"{pa[0]}x{pa[1]}" if pa else "", "x": pa[2] if pa else "", "y": pa[3] if pa else "",
                "z": pa[4] if pa else "", "verdict": "ok",
                "prefix_n": len(bricks), "prefix_sha": psha,
                "pair_dims": "", "pair_x": "", "pair_y": "", "pair_z": "", "pair_gap": "",
                "p_ok": round(f.get("p_ok", ""), 6) if f else "",
                "V": o.get("V", ""), "S": o.get("S", ""), "end_after": "", "fallback": r["fallback_reason"] or "",
            })

with open(L.OUT / "training_signals.tsv", "w", encoding="utf-8", newline="") as fh:
    fh.write("\t".join(COLS) + "\n")
    for d in out_rows:
        fh.write("\t".join(str(d.get(c, "")).replace("\t", " ") for c in COLS) + "\n")

kinds = Counter(d["kind"] for d in out_rows)
# A/B/C episode grades
res = sum(1 for d in out_rows if d["kind"] == "pos")
multi = len({d["ep_id"] for d in out_rows if d["kind"] in ("neg", "futile")})
pairs = defaultdict(int)
for d in out_rows:
    if d["kind"] in ("neg", "futile"):
        pairs[d["ep_id"]] += 1
summ = {
    "n_rows": len(out_rows),
    "kinds": dict(kinds),
    "A_direct_supervision_pairs": kinds.get("neg", 0) + kinds.get("futile", 0),
    "A_positive_targets": kinds.get("pos", 0),
    "A_episodes_with_positive": len({d["ep_id"] for d in out_rows if d["kind"] == "pos"}),
    "B_episodes_with_ge2_rejects": sum(1 for v in pairs.values() if v >= 2),
    "B_extra_ranking_pairs": sum(max(0, v - 1) for v in pairs.values()),
    "C_dead_negative_only": kinds.get("dead", 0),
    "C_episodes_without_positive": len({d["ep_id"] for d in out_rows if d["kind"] == "dead"}),
    "futile_zero_information": kinds.get("futile", 0),
    "futile_share_of_negatives": round(100 * kinds.get("futile", 0) / max(1, kinds.get("futile", 0) + kinds.get("neg", 0) + kinds.get("dead", 0)), 2),
    "distinct_prefixes": len({d["prefix_sha"] for d in out_rows}),
}
json.dump(summ, open(L.OUT / "training_signals_summary.json", "w", encoding="utf-8"), indent=1)
print(json.dumps(summ, indent=1))
