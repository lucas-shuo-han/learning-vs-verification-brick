"""BC-001 Task 3+4 aggregates -> retry_analysis.json.

Two denominators are kept apart everywhere (ticket §Task3):
  * per unsupported rejection  -> unsupported_events.tsv  (4462)
  * per search episode         -> retry_episodes.tsv      (all rejections, restricted view by n_unsup>0)
Scopes: 'all' = every rejection episode, 'unsup' = episodes containing >=1 unsupported veto.
"""
from __future__ import annotations

import csv
import json
import statistics as st
from collections import Counter, defaultdict

import bc001_lib as L

EV = list(csv.DictReader(open(L.OUT / "unsupported_events.tsv", encoding="utf-8"), delimiter="\t"))
EP = list(csv.DictReader(open(L.OUT / "retry_episodes.tsv", encoding="utf-8"), delimiter="\t"))
AUD = json.load(open(L.OUT / "audit.json", encoding="utf-8"))
rows = L.load()
out = {}

num = lambda x: float(x) if x not in ("", None) else None


def mean(xs):
    xs = [x for x in xs if x is not None]
    return round(sum(xs) / len(xs), 4) if xs else None


def median(xs):
    xs = [x for x in xs if x is not None]
    return round(st.median(xs), 4) if xs else None


def scope(n):
    return EP if n == "all" else [e for e in EP if int(e["n_unsup"]) > 0]


# ------------------------------------------------------------------ A. classes
cls = Counter(e["cls"] for e in EV)
out["A_class_distribution"] = {"n_events": len(EV), "counts": dict(cls.most_common()),
                               "pct": {k: round(100 * v / len(EV), 2) for k, v in cls.most_common()}}
out["A_class_by_ckpt"] = {}
for ck in ("ep1", "ep5"):
    sub = [e for e in EV if e["ckpt"] == ck]
    c = Counter(e["cls"] for e in sub)
    out["A_class_by_ckpt"][ck] = {"n": len(sub), "pct": {k: round(100 * c[k] / len(sub), 2) for k in cls}}

zonly_all = pairs_all = 0
for r in rows:
    for i in range(len(r["log"]) - 1):
        a, b = r["log"][i], r["log"][i + 1]
        if a["step"] != b["step"]:
            continue
        pa, pb = L.parse(a["cand"]), L.parse(b["cand"])
        if not pa or not pb:
            continue
        pairs_all += 1
        if (pa[0], pa[1], pa[2], pa[3]) == (pb[0], pb[1], pb[2], pb[3]) and pa[4] != pb[4]:
            zonly_all += 1
out["A_z_only_shifts_any_transition"] = {"n_pairs_in_step": pairs_all, "n_z_only": zonly_all}

# ------------------------------------------------------------------ B. fate of the next candidate
out["B_next_res_by_cls"] = {}
for k in cls:
    sub = [e for e in EV if e["cls"] == k]
    out["B_next_res_by_cls"][k] = {"n": len(sub), "counts": dict(Counter(e["next_res"] or "(none)" for e in sub).most_common())}
out["B_next_res_overall"] = dict(Counter(e["next_res"] or "(none)" for e in EV).most_common())

rep = Counter(e["repair"] or "(none)" for e in EV)
out["B_repair"] = {"n": len(EV), "counts": dict(rep.most_common()),
                   "pct": {k: round(100 * v / len(EV), 2) for k, v in rep.most_common()}}
out["B_repair_by_cls"] = {}
for k in cls:
    sub = [e for e in EV if e["cls"] == k]
    c = Counter(e["repair"] or "(none)" for e in sub)
    out["B_repair_by_cls"][k] = {"n": len(sub), **{kk: round(100 * vv / len(sub), 2) for kk, vv in c.items()}}
out["B_repair_by_ckpt"] = {}
for ck in ("ep1", "ep5"):
    sub = [e for e in EV if e["ckpt"] == ck]
    c = Counter(e["repair"] or "(none)" for e in sub)
    out["B_repair_by_ckpt"][ck] = {"n": len(sub), **{kk: round(100 * vv / len(sub), 2) for kk, vv in c.items()}}

# ------------------------------------------------------------------ C. distance / gap
gp = [num(e["gap"]) for e in EV if e["gap"] != ""]
out["C_gap"] = {"n": len(gp), "mean": mean(gp), "median": median(gp),
                "pct_gap_le2": round(100 * sum(1 for g in gp if g <= 2) / len(gp), 2),
                "pct_gap_ge5": round(100 * sum(1 for g in gp if g >= 5) / len(gp), 2)}
cd = [num(e["centroid_dist"]) for e in EV if e["centroid_dist"] != ""]
out["C_centroid_dist"] = {"n": len(cd), "mean": mean(cd), "median": median(cd),
                          "p90": round(sorted(cd)[int(0.9 * len(cd))], 3)}
out["C_centroid_dist_pct"] = {"<1": round(100 * sum(1 for d in cd if d < 1) / len(cd), 2),
                              "1-3": round(100 * sum(1 for d in cd if 1 <= d < 3) / len(cd), 2),
                              "3-6": round(100 * sum(1 for d in cd if 3 <= d < 6) / len(cd), 2),
                              ">=6": round(100 * sum(1 for d in cd if d >= 6) / len(cd), 2)}

# ------------------------------------------------------------------ D. wasted budget
known = sum(int(e["next_is_known_bad"]) for e in EV)
withnext = [e for e in EV if e["next_res"] not in ("(none)", "")]
out["D_waste"] = {
    "identical_retry_events": cls.get("R1_repeat", 0),
    "identical_retry_pct": round(100 * cls.get("R1_repeat", 0) / len(EV), 2),
    "R1_repeat_next_res_unsupported": sum(1 for e in EV if e["cls"] == "R1_repeat" and e["next_res"] == "unsupported"),
    "next_reproposes_known_bad": known,
    "next_reproposes_known_bad_pct": round(100 * known / len(EV), 2),
    "known_bad_next_res_ok": sum(1 for e in EV if int(e["next_is_known_bad"]) and e["next_res"] == "ok"),
    "rejections_in_R2_on_arms": sum(1 for r in rows if "sup" in r["_cond"] and "nosup" not in r["_cond"]
                                    for e in r["log"] if e["res"] not in ("ok", "eos")),
    "unsupported_in_R2_on_arms": AUD["verdict_counts"]["unsupported"],
}
out["D_change_rates"] = {
    "n_with_next_candidate": len(withnext),
    "pct_xy_changed": round(100 * sum(int(e["xy_changed"]) for e in withnext) / len(withnext), 2),
    "pct_dims_changed": round(100 * sum(int(e["dims_changed"]) for e in withnext) / len(withnext), 2),
    "pct_z_changed": round(100 * sum(int(e["z_changed"]) for e in withnext) / len(withnext), 2),
    "pct_any_change": round(100 * sum(1 for e in withnext if "1" in (e["xy_changed"], e["dims_changed"], e["z_changed"]))
                            / len(withnext), 2),
    "pct_next_ok": round(100 * sum(1 for e in withnext if e["next_res"] == "ok") / len(withnext), 2),
}

# ------------------------------------------------------------------ E. episodes by scope
out["E_scopes"] = {}
for sc in ("all", "unsup"):
    ep = scope(sc)
    lens = [int(e["n_entries"]) for e in ep]
    acc = [int(e["accept_try"]) for e in ep if e["outcome"] == "accept"]
    Rk, Ak = Counter(), Counter()
    for e in ep:
        n = int(e["n_entries"])
        for k in range(n):
            Rk[k] += 1
        if e["outcome"] == "accept":
            Ak[n] += 1
            Rk[n] += 1
    d = {
        "n_episodes": len(ep),
        "n_structures": len({e["ep_id"].rsplit("|", 1)[0] for e in ep}),
        "outcome": dict(Counter(e["outcome"] for e in ep).most_common()),
        "resolve_pct": round(100 * sum(1 for e in ep if e["outcome"] == "accept") / len(ep), 2),
        "end_reason": dict(Counter(e["end_reason"] or "(accept)" for e in ep).most_common()),
        "len_mean": round(sum(lens) / len(lens), 3), "len_median": st.median(lens), "len_max": max(lens),
        "len_hist": dict(sorted(Counter(lens).items())),
        "accept_try_mean": round(sum(acc) / len(acc), 3) if acc else None,
        "accept_try_median": st.median(acc) if acc else None,
        "accept_try_hist": dict(sorted(Counter(acc).items())),
        "repeat": {
            "n_with_consec_repeat": sum(1 for e in ep if int(e["n_repeat_consec"]) > 0),
            "pct_with_consec_repeat": round(100 * sum(1 for e in ep if int(e["n_repeat_consec"]) > 0) / len(ep), 2),
            "total_consec_repeats": sum(int(e["n_repeat_consec"]) for e in ep),
            "total_any_repeats": sum(int(e["n_repeat_any"]) for e in ep),
            "mean_entries": round(sum(lens) / len(lens), 3),
            "mean_unique_cands": round(sum(int(e["n_unique_cands"]) for e in ep) / len(ep), 3),
            "mean_unique_pos": round(sum(int(e["n_unique_pos"]) for e in ep) / len(ep), 3),
        },
        "hazard": {k: {"reached": Rk[k], "accepted": Ak[k], "hazard": round(Ak[k] / Rk[k], 4)} for k in sorted(Rk)},
        "geometry": {
            "mean_max_gap": mean([num(e["max_gap"]) for e in ep]),
            "mean_max_dist": mean([num(e["max_dist"]) for e in ep]),
            "max_dist_by_len": {},
        },
        "p_ok": {"mean": mean([num(e["p_ok"]) for e in ep if e["p_ok"] != ""]),
                 "median": median([num(e["p_ok"]) for e in ep if e["p_ok"] != ""]),
                 "mean_p_free": mean([num(e["p_free"]) for e in ep if e["p_free"] != ""])},
    }
    for lo, hi in ((1, 1), (2, 3), (4, 7), (8, 15), (16, 32)):
        sub = [num(e["max_dist"]) for e in ep if lo <= int(e["n_entries"]) <= hi]
        d["geometry"]["max_dist_by_len"][f"{lo}-{hi}"] = {"n": len(sub), "mean": mean(sub)}
    out["E_scopes"][sc] = d

# ------------------------------------------------------------------ F. feasibility vs realised
p_ok_a = [num(e["p_ok"]) for e in EP if e["p_ok"] != ""]
out["F_feasibility"] = {"n_states": len(p_ok_a), "mean_p_ok": mean(p_ok_a), "median_p_ok": median(p_ok_a),
                        "mean_p_free": mean([num(e["p_free"]) for e in EP if e["p_free"] != ""]),
                        "implied_draws_uniform": round(1 / mean(p_ok_a), 2) if mean(p_ok_a) else None,
                        "p_ok_hist": {}}
for lo, hi in ((0, 0.02), (0.02, 0.05), (0.05, 0.1), (0.1, 0.2), (0.2, 0.5), (0.5, 1.01)):
    out["F_feasibility"]["p_ok_hist"][f"{lo}-{hi}"] = sum(1 for p in p_ok_a if lo <= p < hi)

first_ok = first_all = 0
for r in rows:
    if "nosup" in r["_cond"] or "sup" not in r["_cond"]:
        continue
    per = defaultdict(list)
    for e in r["log"]:
        per[e["step"]].append(e)
    for s, es in per.items():
        first_all += 1
        if es[0]["res"] == "ok":
            first_ok += 1
out["F_first_try"] = {"n_steps": first_all, "n_first_try_ok": first_ok,
                      "first_try_accept_rate": round(first_ok / first_all, 4)}

# resolution rate vs p_ok decile
buck = defaultdict(lambda: [0, 0])
for e in EP:
    p = num(e["p_ok"])
    if p is None:
        continue
    b = "<=0.04" if p <= 0.04 else ("0.04-0.06" if p <= 0.06 else ("0.06-0.08" if p <= 0.08 else ">0.08"))
    buck[b][1] += 1
    if e["outcome"] == "accept":
        buck[b][0] += 1
out["F_resolve_by_p_ok"] = {k: {"n": v[1], "resolve_pct": round(100 * v[0] / v[1], 2)} for k, v in sorted(buck.items())}

# ------------------------------------------------------------------ G. by label
by_lab = defaultdict(lambda: {"n": 0, "cls": Counter(), "rep": Counter(), "ep": 0, "res": 0, "len": []})
for e in EV:
    d = by_lab[e["label"]]
    d["n"] += 1
    d["cls"][e["cls"]] += 1
    d["rep"][e["repair"] or "(none)"] += 1
for e in EP:
    d = by_lab[e["label"]]
    d["ep"] += 1
    d["len"].append(int(e["n_entries"]))
    if e["outcome"] == "accept":
        d["res"] += 1
out["G_by_label"] = {}
for k, d in sorted(by_lab.items(), key=lambda kv: -kv[1]["n"]):
    out["G_by_label"][k] = {"n_events": d["n"], "n_episodes": d["ep"],
                            "repeat_pct": round(100 * d["cls"]["R1_repeat"] / d["n"], 2),
                            "local_pct": round(100 * d["cls"]["R4_local"] / d["n"], 2),
                            "far_pct": round(100 * d["cls"]["R5_far"] / d["n"], 2),
                            "repair_none_pct": round(100 * d["rep"]["none"] / d["n"], 2),
                            "resolve_pct": round(100 * d["res"] / d["ep"], 2) if d["ep"] else None,
                            "mean_len": round(sum(d["len"]) / len(d["len"]), 3) if d["len"] else None}

# ------------------------------------------------------------------ H. ep1 vs ep5
out["H_ckpt"] = {}
for ck in ("ep1", "ep5"):
    ep = [e for e in scope("unsup") if e["ckpt"] == ck]
    lens_c = [int(e["n_entries"]) for e in ep]
    acc_c = [int(e["accept_try"]) for e in ep if e["outcome"] == "accept"]
    out["H_ckpt"][ck] = {
        "n_events": sum(1 for e in EV if e["ckpt"] == ck),
        "n_episodes": len(ep),
        "resolve_pct": round(100 * sum(1 for e in ep if e["outcome"] == "accept") / len(ep), 2),
        "len_mean": round(sum(lens_c) / len(lens_c), 3),
        "len_median": st.median(lens_c),
        "accept_try_mean": round(sum(acc_c) / len(acc_c), 3) if acc_c else None,
        "repeat_pct_of_candidates": round(100 * sum(int(e["n_repeat_consec"]) for e in ep) / sum(lens_c), 2),
        "mean_p_ok": mean([num(e["p_ok"]) for e in ep if e["p_ok"] != ""]),
        "mean_unique_pos": round(sum(int(e["n_unique_pos"]) for e in ep) / len(ep), 3),
        "n_structures": len({e["ep_id"].rsplit("|", 1)[0] for e in ep}),
    }

# ------------------------------------------------------------------ I. relation to final validity
sup_oc = L.outcome_map()
out["I_validity"] = {}
for V in ("0", "1"):
    sel = [r for r in rows if "sup" in r["_cond"] and "nosup" not in r["_cond"]
           and sup_oc.get((r["_tag"], r["structure_id"]), {}).get("V") == V]
    eps_sel = [e for e in scope("unsup") if any(e["ep_id"].startswith(r["_tag"] + "|" + str(r["idx"]) + "|") for r in sel)]
    out["I_validity"][f"V={V}"] = {
        "n_structures": len(sel),
        "pct_with_unsupported_episode": round(100 * len({e["ep_id"].rsplit('|', 1)[0] for e in eps_sel}) / len(sel), 2) if sel else None,
        "mean_episodes_per_structure": round(len(eps_sel) / len(sel), 3) if sel else None,
        "mean_unsup_events_per_structure": round(sum(int(e["n_unsup"]) for e in eps_sel) / len(sel), 3) if sel else None,
        "mean_fallback_free_lines": round(sum(r["n_free_lines"] for r in sel) / len(sel), 3) if sel else None,
    }
fbv = defaultdict(Counter)
for r in rows:
    if "sup" in r["_cond"] and "nosup" not in r["_cond"]:
        fbv[str(r["fallback_reason"])][sup_oc.get((r["_tag"], r["structure_id"]), {}).get("V", "?")] += 1
out["I_fallback_vs_V"] = {k: dict(v) for k, v in fbv.items()}
out["I_v_counts"] = {f"V={V}": sum(1 for r in rows if "sup" in r["_cond"] and "nosup" not in r["_cond"]
                                  and sup_oc.get((r["_tag"], r["structure_id"]), {}).get("V") == V)
                     for V in ("0", "1")}

json.dump(out, open(L.OUT / "retry_analysis.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print(json.dumps({k: out[k] for k in ("A_class_distribution", "B_next_res_overall", "B_repair",
                                      "D_waste", "D_change_rates", "F_first_try",
                                      "F_resolve_by_p_ok", "I_validity", "I_fallback_vs_V",
                                      "I_v_counts")}, ensure_ascii=False, indent=1))
for sc in ("all", "unsup"):
    d = out["E_scopes"][sc]
    print(sc, {k: d[k] for k in ("n_episodes", "n_structures", "resolve_pct", "len_mean", "len_median",
                                 "accept_try_mean", "accept_try_median", "repeat", "p_ok", "geometry")})
print("hazard unsup", {k: v["hazard"] for k, v in out["E_scopes"]["unsup"]["hazard"].items()})
print("H", json.dumps(out["H_ckpt"], ensure_ascii=False))
