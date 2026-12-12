"""BC-002 Task 4: assemble fallback_transitions.tsv + fallback_audit.json.

Joins: boundaries.json (R1-R4 layer verdicts), prefix_gurobi.json (A under the frozen protocol),
frozen gurobi_ablation.json (B), stop_gurobi.json (sensitivity variant), fallback_bricks.tsv (Task 2).
"""
from __future__ import annotations

import csv
import json
import statistics as st
from collections import Counter, defaultdict

import bc002_lib as L

B = json.load(open(L.HERE / "boundaries.json", encoding="utf-8"))
pre = json.load(open(L.HERE / "prefix_gurobi.json", encoding="utf-8"))
stop = json.load(open(L.HERE / "stop_gurobi.json", encoding="utf-8"))
frozen = L.frozen_gurobi()
BR = list(csv.DictReader(open(L.HERE / "fallback_bricks.tsv", encoding="utf-8"), delimiter="\t"))
by_struct = defaultdict(lambda: Counter())
for x in BR:
    te = (x["tag"], int(x["idx"]))
    for k in ("illegal", "collides", "collides_with_prefix", "unsupported", "floats_final", "grounded_at_insert"):
        if x[k] == "1":
            by_struct[te][k] += 1
    if x["in_bounds"] == "0":
        by_struct[te]["oob"] += 1

COLS = ["key", "tag", "ckpt", "cond", "seed", "idx", "label", "reason", "fallback_step",
        "prefix_n", "suffix_n", "full_n",
        "A_fail", "A_ok", "B_fail", "B_ok", "trans", "B_first_bad_in_suffix",
        "A_r1", "A_r2", "A_r3", "A_r4", "B_r1", "B_r2", "B_r3", "B_r4",
        "struct_A_ok", "struct_B_ok", "trans_struct",
        "first_illegal_k", "first_illegal_type",
        "suffix_illegal", "suffix_collide", "suffix_oob", "suffix_unsup", "suffix_float", "suffix_ungrounded",
        "S_fail", "S_ok", "trans_S"]

rows_out = []
for o in B["rows"]:
    te = (o["tag"], o["idx"])
    a = pre.get(o["key"], {})
    b = frozen.get(o["key"], {})
    s = stop.get(o["key"], {})
    A_ok, B_ok, S_ok = bool(a.get("ok")), bool(b.get("ok")), bool(s.get("ok"))
    gp, gf = o["prefix"], o["full"]
    sa = bool(gp and gp["r1_ok"] and gp["r2_ok"] and gp["r3_ok"] and gp["r4_ok"])
    sb = bool(gf["r1_ok"] and gf["r2_ok"] and gf["r3_ok"] and gf["r4_ok"])
    fib = next((int(x["k"]) for x in BR if x["tag"] == o["tag"] and int(x["idx"]) == o["idx"] and x["is_fib"] == "1"), None)
    fib_type = ""
    if fib is not None:
        fr = next(x for x in BR if x["tag"] == o["tag"] and int(x["idx"]) == o["idx"] and x["is_fib"] == "1")
        fib_type = ("format" if fr["fmt_ok"] == "0" else "dims" if fr["dims_ok"] == "0"
                    else "out_of_bounds" if fr["in_bounds"] == "0" else "collision" if fr["collides"] == "1"
                    else "unsupported")
    d = by_struct[te]
    rows_out.append({
        "key": o["key"], "tag": o["tag"], "ckpt": o["ckpt"], "cond": o["cond"], "seed": o["seed"],
        "idx": o["idx"], "label": o["label"], "reason": o["fallback_reason"], "fallback_step": o["fallback_step"],
        "prefix_n": o["prefix_n"], "suffix_n": o["suffix_n"], "full_n": o["full_n"],
        "A_fail": a.get("failure", ""), "A_ok": int(A_ok) if o["prefix_n"] else 0,
        "B_fail": b.get("failure", ""), "B_ok": int(B_ok),
        "trans": ("VV" if A_ok and B_ok else "VI" if A_ok else "IV" if B_ok else "II"),
        "B_first_bad_in_suffix": (int(b["first_bad_index"]) >= o["prefix_n"]) if b.get("first_bad_index") is not None else "",
        "A_r1": int(bool(gp and gp["r1_ok"])), "A_r2": int(bool(gp and gp["r2_ok"])),
        "A_r3": int(bool(gp and gp["r3_ok"])), "A_r4": int(bool(gp and gp["r4_ok"])),
        "B_r1": int(bool(gf["r1_ok"])), "B_r2": int(bool(gf["r2_ok"])),
        "B_r3": int(bool(gf["r3_ok"])), "B_r4": int(bool(gf["r4_ok"])),
        "struct_A_ok": int(sa), "struct_B_ok": int(sb),
        "trans_struct": ("VV" if sa and sb else "VI" if sa else "IV" if sb else "II"),
        "first_illegal_k": "" if fib is None else fib, "first_illegal_type": fib_type,
        "suffix_illegal": d["illegal"], "suffix_collide": d["collides"], "suffix_oob": d["oob"],
        "suffix_unsup": d["unsupported"], "suffix_float": d["floats_final"], "suffix_ungrounded": d["grounded_at_insert"],
        "S_fail": s.get("failure", ""), "S_ok": int(S_ok),
        "trans_S": ("VV" if S_ok and B_ok else "VI" if S_ok else "IV" if B_ok else "II"),
    })

with open(L.HERE / "fallback_transitions.tsv", "w", encoding="utf-8", newline="") as fh:
    fh.write("\t".join(COLS) + "\n")
    for d in rows_out:
        fh.write("\t".join(str(d.get(c, "")) for c in COLS) + "\n")


def four(rs, akey, bkey):
    c = Counter((r[akey], r[bkey]) for r in rs)
    return {"VV": c[(1, 1)], "VI": c[(1, 0)], "IV": c[(0, 1)], "II": c[(0, 0)]}


def pct(n, d):
    return round(100 * n / d, 2) if d else None


main = [r for r in rows_out if r["prefix_n"] > 0]
zero = [r for r in rows_out if r["prefix_n"] == 0]
out = {}

out["scope"] = {"n_fallback_structures": len(rows_out),
                "by_reason": dict(Counter(r["reason"] for r in rows_out)),
                "n_prefix_nonempty": len(main), "n_prefix_empty": len(zero),
                "assertions": B["asserts"]}

# ---- Task 3: frozen 4-way on the 175 real fallbacks
for nm, rs in (("main", main), ("B0", zero), ("all", rows_out)):
    t = four(rs, "A_ok", "B_ok")
    out[f"T3_frozen_{nm}"] = {"n": len(rs), **t,
                              "A_valid_pct": pct(t["VV"] + t["VI"], len(rs)),
                              "B_valid_pct": pct(t["VV"] + t["IV"], len(rs))}
    ts = four(rs, "struct_A_ok", "struct_B_ok")
    out[f"T3_struct_{nm}"] = {"n": len(rs), **ts,
                              "A_valid_pct": pct(ts["VV"] + ts["VI"], len(rs)),
                              "B_valid_pct": pct(ts["VV"] + ts["IV"], len(rs))}
    s = four(rs, "S_ok", "B_ok")
    out[f"T3_stop_{nm}"] = {"n": len(rs), **s,
                            "S_valid_pct": pct(s["VV"] + s["VI"], len(rs)),
                            "B_valid_pct": pct(s["VV"] + s["IV"], len(rs))}

# ---- per-layer pass rates on the 175
layer = {}
for side in ("A", "B"):
    layer[side] = {f"r{i}": sum(r[f"{side}_r{i}"] for r in main) for i in (1, 2, 3, 4)}
    layer[side]["check_ok"] = sum(r[f"{side}_ok"] for r in main)
out["T3_layers_main"] = {"n": len(main), **layer,
                         "pct": {side: {k: pct(v, len(main)) for k, v in layer[side].items()} for side in layer}}

# ---- attribution: where is the first bad brick of B?
att = Counter()
for r in main:
    if r["B_ok"]:
        att["B_valid"] += 1
    elif r["B_first_bad_in_suffix"] == 1:
        att["first_bad_in_suffix"] += 1
    elif r["B_first_bad_in_suffix"] == 0:
        att["first_bad_in_prefix"] += 1
    else:
        att["no_index"] += 1
out["T4_attribution"] = {"n": len(main), **dict(att),
                         "suffix_share_of_B_invalid_pct": pct(att["first_bad_in_suffix"],
                                                              att["first_bad_in_suffix"] + att["first_bad_in_prefix"] + att["no_index"]),
                         "VI_over_VI_plus_II_pct": pct(out["T3_frozen_main"]["VI"],
                                                       out["T3_frozen_main"]["VI"] + out["T3_frozen_main"]["II"])}

# ---- Task 4.1: FIB types
out["T4_fib"] = {}
for nm, rs in (("main", main), ("B0", zero)):
    c = Counter(r["first_illegal_type"] or "(none)" for r in rs)
    out["T4_fib"][nm] = {"n": len(rs), "counts": dict(c.most_common()),
                         "pct": {k: pct(v, len(rs)) for k, v in c.most_common()},
                         "with_fib": sum(1 for r in rs if r["first_illegal_k"] != ""),
                         "fib_at_k0": sum(1 for r in rs if r["first_illegal_k"] == 0),
                         "fib_k_hist": dict(sorted(Counter(min(int(r["first_illegal_k"]), 20)
                                                           for r in rs if r["first_illegal_k"] != "").items()))}

# ---- Task 4.2/4.3: what the suffix does to the structure
out["T4_suffix_effects"] = {}
for nm, rs in (("main", main), ("B0", zero)):
    n = sum(r["suffix_n"] for r in rs)
    out["T4_suffix_effects"][nm] = {
        "n_structures": len(rs), "n_suffix_bricks": n,
        "illegal_bricks": sum(r["suffix_illegal"] for r in rs),
        "collide": sum(r["suffix_collide"] for r in rs),
        "out_of_bounds": sum(r["suffix_oob"] for r in rs),
        "unsupported": sum(r["suffix_unsup"] for r in rs),
        "floating_in_final": sum(r["suffix_float"] for r in rs),
        "ungrounded_at_insert": sum(r["suffix_ungrounded"] for r in rs),
    }
    for k in ("illegal_bricks", "collide", "out_of_bounds", "unsupported", "floating_in_final", "ungrounded_at_insert"):
        out["T4_suffix_effects"][nm][k + "_pct"] = pct(out["T4_suffix_effects"][nm][k], n)

# ---- Task 4.5: is the fallback needed at all?
out["T4_needed"] = {
    "A_valid_B_valid": out["T3_frozen_main"]["VV"],
    "A_valid_B_invalid": out["T3_frozen_main"]["VI"],
    "A_invalid_B_valid": out["T3_frozen_main"]["IV"],
    "A_invalid_B_invalid": out["T3_frozen_main"]["II"],
    "suffix_repaired": out["T3_frozen_main"]["IV"],
    "suffix_broke": out["T3_frozen_main"]["VI"],
}

# ---- Task 4.4: ep1 vs ep5, paired on (idx, seed)
pair = defaultdict(dict)
for r in main:
    pair[(r["idx"], r["seed"])][r["ckpt"]] = r
out["T4_ckpt"] = {}
for ck in ("ep1", "ep5"):
    rs = [r for r in main if r["ckpt"] == ck]
    out["T4_ckpt"][ck] = {
        "n": len(rs),
        "A_valid_pct": pct(sum(r["A_ok"] for r in rs), len(rs)),
        "B_valid_pct": pct(sum(r["B_ok"] for r in rs), len(rs)),
        "VI_pct": pct(sum(1 for r in rs if r["trans"] == "VI"), len(rs)),
        "prefix_n_median": st.median([r["prefix_n"] for r in rs]),
        "suffix_n_median": st.median([r["suffix_n"] for r in rs]),
        "suffix_illegal_pct": pct(sum(r["suffix_illegal"] for r in rs), sum(r["suffix_n"] for r in rs)),
        "stop_valid_pct": pct(sum(r["S_ok"] for r in rs), len(rs)),
    }
both = [k for k, v in pair.items() if len(v) == 2]
out["T4_ckpt_paired"] = {
    "n_pairs": len(both),
    "ep1_only_A_valid": sum(1 for k in both if pair[k]["ep1"]["A_ok"] and not pair[k]["ep5"]["A_ok"]),
    "ep5_only_A_valid": sum(1 for k in both if pair[k]["ep5"]["A_ok"] and not pair[k]["ep1"]["A_ok"]),
    "ep1_only_B_valid": sum(1 for k in both if pair[k]["ep1"]["B_ok"] and not pair[k]["ep5"]["B_ok"]),
    "ep5_only_B_valid": sum(1 for k in both if pair[k]["ep5"]["B_ok"] and not pair[k]["ep1"]["B_ok"]),
    "mean_prefix_n_ep1": round(sum(pair[k]["ep1"]["prefix_n"] for k in both) / len(both), 2),
    "mean_prefix_n_ep5": round(sum(pair[k]["ep5"]["prefix_n"] for k in both) / len(both), 2),
}

# ---- Task 4.6: by category
lab = defaultdict(lambda: {"n": 0, "VI": 0, "A_ok": 0, "B_ok": 0, "S_ok": 0, "suf": 0, "bad": 0})
for r in main:
    d = lab[r["label"]]
    d["n"] += 1
    d["A_ok"] += r["A_ok"]
    d["B_ok"] += r["B_ok"]
    d["S_ok"] += r["S_ok"]
    d["VI"] += 1 if r["trans"] == "VI" else 0
    d["suf"] += r["suffix_n"]
    d["bad"] += r["suffix_illegal"]
out["T4_label"] = {k: {"n_structures": v["n"], "A_valid": v["A_ok"], "B_valid": v["B_ok"],
                       "S_valid": v["S_ok"], "VI": v["VI"],
                       "B_valid_pct": pct(v["B_ok"], v["n"]),
                       "suffix_illegal_pct": pct(v["bad"], v["suf"])}
                  for k, v in sorted(lab.items(), key=lambda kv: -kv[1]["n"])}

json.dump(out, open(L.HERE / "fallback_audit.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print(json.dumps({k: out[k] for k in ("scope", "T3_frozen_main", "T3_frozen_all", "T3_struct_main",
                                      "T3_stop_main", "T3_stop_all", "T3_layers_main", "T4_attribution",
                                      "T4_fib", "T4_needed", "T4_ckpt", "T4_ckpt_paired")},
                 ensure_ascii=False, indent=1))
print("suffix effects:", json.dumps(out["T4_suffix_effects"], ensure_ascii=False))
