"""Correction-trajectory analysis for MECH-1 run files (descriptive; no training).
python traj.py RUN.jsonl [RUN2.jsonl ...] > out.json"""
import collections
import json
import sys

import numpy as np

rows = [json.loads(l) for f in sys.argv[1:] for l in open(f, encoding="utf-8")]
seen, R = set(), []
for r in rows:
    if r["structure_id"] not in seen:
        seen.add(r["structure_id"])
        R.append(r)
out = {"prompts": len(R)}

# 1. failure types of the official first pass (H)
ft = collections.Counter()
for r in R:
    p = r["arms"]["H"]["phys"]
    v = p["verdict"]
    if v == "STABLE":
        ft["stable"] += 1
    elif v == "UNSTABLE":
        ft["unstable_floating" if p.get("floating") else ("unstable_disconnected" if not p.get("conn") else "unstable_forces_only")] += 1
    else:
        ft["indet_" + str(p.get("reason"))] += 1
out["H_first_pass_failure_types"] = dict(ft)
nt = collections.Counter(r["arms"]["N"]["phys"].get("reason") if r["arms"]["N"]["phys"]["verdict"] == "INDETERMINATE" else r["arms"]["N"]["phys"]["verdict"] for r in R)
out["N_outcomes"] = dict(nt)

# 2. rejection events: likelihood of rejected vs accepted proposal at the same prefix
for a in ("R", "H", "S"):
    rs, lp_rej, lp_acc, T, nprop, steps = collections.Counter(), [], [], [], [], 0
    for r in R:
        v = r["arms"][a]
        for e in v["log"] or []:
            steps += 1
            nprop.append(e["n"])
            T.append(e["T"])
            for k, c in e["rs"].items():
                rs[k] += c
            for b, why, lp, cnt in e["rej"]:
                lp_rej.append(lp)
            if e["acc"] != "EOS":
                lp_acc.append(e["lp"])
    out[f"{a}_rejection"] = {"steps_with_rejection": steps, "reasons": dict(rs), "proposals_per_step_median": float(np.median(nprop)) if nprop else None,
                             "proposals_per_step_p90": float(np.percentile(nprop, 90)) if nprop else None,
                             "share_repeat": rs["repeat"] / max(1, sum(rs.values())), "T_max_median": float(np.median(T)) if T else None,
                             "logp_rejected_median": float(np.median(lp_rej)) if lp_rej else None,
                             "logp_accepted_median": float(np.median(lp_acc)) if lp_acc else None,
                             "share_rejected_more_likely_than_accepted": None}

# 3. rollback: where the cut falls, what the bad brick is, repair outcome
for a in ("G6", "G0", "C", "SG", "X"):
    cutpos, kept, nbad, fl, att_to_fix, fixed, never, regen_props = [], [], [], 0, [], 0, 0, []
    for r in R:
        tr = r["arms"][a]["trace"]
        for t in tr[:-1]:
            if t["n"]:
                kept.append(t.get("kept", 0) / t["n"])
            if t.get("bad"):
                cutpos.append(t["bad"][0] / max(1, t["n"]))
            nbad.append(t.get("nbad", 0))
            fl += bool(t.get("float"))
            regen_props.append(t["props"])
        ok = tr[-1]["verdict"] == "STABLE" and tr[-1]["end"] == "eos"
        if len(tr) > 1:
            if ok:
                fixed += 1
                att_to_fix.append(len(tr) - 1)
            else:
                never += 1
    out[f"{a}_rollback"] = {"prompts_rolled_back": fixed + never, "repaired": fixed, "not_repaired": never,
                            "regens_to_repair_median": float(np.median(att_to_fix)) if att_to_fix else None,
                            "kept_fraction_median": float(np.median(kept)) if kept else None,
                            "first_bad_brick_position_median": float(np.median(cutpos)) if cutpos else None,
                            "failed_attempts_with_floating_bricks": fl, "failed_attempts": len(kept)}

# 4. candidate post-training signal counts
pairs_local = sum(len(e["rej"]) for r in R for e in (r["arms"]["S"]["log"] or []))
pairs_rb = sum(1 for r in R for t in r["arms"]["G6"]["trace"][:-1])
repaired_traj = sum(1 for r in R if len(r["arms"]["G6"]["trace"]) > 1 and r["arms"]["G6"]["trace"][-1]["verdict"] == "STABLE" and r["arms"]["G6"]["end"] == "eos")
clean = sum(1 for r in R if r["arms"]["SG"]["phys"]["verdict"] == "STABLE" and r["arms"]["SG"]["end"] == "eos")
out["signal_counts"] = {"local_rejection_pairs_S (prefix, rejected brick, accepted brick)": pairs_local,
                        "rollback_failed_continuations_G6": pairs_rb, "G6_repaired_trajectories": repaired_traj,
                        "SG_final_STABLE_EOS_structures (filtered SFT targets)": clean}
print(json.dumps(out, indent=1))
