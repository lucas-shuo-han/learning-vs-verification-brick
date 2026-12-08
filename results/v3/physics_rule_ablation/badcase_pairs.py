"""Paired bad-case extraction for the R2 ablation (offline only; nothing is generated here).

Reads the frozen 540 outputs (`runs/`, `per_sample.tsv`, `failure_modes.json`,
`clip_ablation.json`, `img/`) and pairs them by (checkpoint, seed, prompt) across
B50_sup (old validator: R1+R2) and B50_nosup (R1 only).

Key point the pairing analysis has to settle, because it decides what a "pair" may be
read as: both arms draw the *same* per-step sampling seed sequence (the seed is derived
from the step index, not from a running RNG), so up to the first step where R2 and
R1-only make different decisions the two logs are brick-for-brick identical.  We measure
  - k   = length of the common accepted-brick prefix,
  - whether at step k both arms were offered the same candidate text and only the
    verdict differed (a genuine counterfactual fork), and
  - whether the per-step seeds stay aligned after the fork.
After the fork the contexts differ, so everything downstream is a *consequence* of the
fork, not parallel evidence about the same structure.

Outputs: badcase_pairs.json (machine-readable), and the tables the report is built from.
"""
from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DEV = ROOT / "data/splits/p4_val30.jsonl"
IMG = HERE / "img"


def rows_csv():
    return list(csv.DictReader(open(HERE / "per_sample.tsv", encoding="utf-8"), delimiter="\t"))


def jload(name):
    return json.load(open(HERE / name, encoding="utf-8"))


def run_logs(tag):
    return {r["structure_id"]: r for r in
            (json.loads(l) for l in open(HERE / "runs" / f"{tag}.jsonl", encoding="utf-8"))}


def accepted(rec):
    return [(e["step"], e["cand"]) for e in rec["log"] if e["res"] == "ok"]


def img_path(tag, sid):
    return IMG / f"{tag}__{sid}.png"


def main():
    rows = rows_csv()
    fm = jload("failure_modes.json")["per_structure"]
    clip = jload("clip_ablation.json")
    dev = {json.loads(l)["structure_id"]: json.loads(l)
           for l in DEV.read_text(encoding="utf-8").splitlines() if l.strip()}
    by = {(r["ckpt"], r["cond"], int(r["seed"]), r["prompt"]): r for r in rows}

    out = {"pairs": [], "classes": {}}
    for ck in ("ep1", "ep5"):
        for sd in (0, 1, 2):
            tags = {"sup": f"eval_ruleab_{ck}_B50_sup_s{sd}",
                    "nosup": f"eval_ruleab_{ck}_B50_nosup_s{sd}"}
            L = {k: run_logs(t) for k, t in tags.items()}
            prompts = sorted({r["prompt"] for r in rows
                              if r["ckpt"] == ck and r["cond"] == "B50_sup" and int(r["seed"]) == sd})
            for p in prompts:
                a, b = by[(ck, "B50_sup", sd, p)], by[(ck, "B50_nosup", sd, p)]
                ra, rb = L["sup"][p], L["nosup"][p]
                pa, pb = accepted(ra), accepted(rb)
                k = 0
                while k < min(len(pa), len(pb)) and pa[k][1] == pb[k][1]:
                    k += 1
                # step index at which the arms part company (they share the prefix k)
                sa = [e for e in ra["log"] if e["step"] == k]
                sb = [e for e in rb["log"] if e["step"] == k]
                same_cand = bool(sa and sb and sa[0]["cand"] == sb[0]["cand"])
                verdict_differs = bool(sa and sb and sa[0]["res"] != sb[0]["res"])
                # seeds are seed_of(base_seed, prompt_idx, step, tries) -> per (step, try) they are
                # shared by construction; measure whether that holds in the frozen logs
                ea = {(e["step"], e["try"]): e["seed"] for e in ra["log"]}
                eb = {(e["step"], e["try"]): e["seed"] for e in rb["log"]}
                shared = set(ea) & set(eb)
                seed_agree = sum(ea[k] == eb[k] for k in shared)
                if not (sa and sb):
                    why = "one arm ended at step k"
                elif same_cand:
                    why = "same candidate, verdict differs"
                else:
                    why = "different candidate at step k"
                rec = {
                    "ckpt": ck, "seed": sd, "prompt": p, "label": a["label"],
                    "caption": dev[p]["caption"] if p in dev and "caption" in dev[p] else a["label"],
                    "sup": {"tag": tags["sup"], "key": a["key"], "V": int(a["V"]), "S": int(a["S"]),
                            "J": int(a["V"]) * int(a["S"]), "end": a["end"],
                            "n_bricks": int(a["n_bricks"]), "checks": int(a["checks"]),
                            "rej": int(a["rejections"]), "fallback": a["fallback"],
                            "gurobi": a["gurobi"], "clip_top1": a["clip_top1"],
                            "margin": float(a["margin"])},
                    "nosup": {"tag": tags["nosup"], "key": b["key"], "V": int(b["V"]), "S": int(b["S"]),
                              "J": int(b["V"]) * int(b["S"]), "end": b["end"],
                              "n_bricks": int(b["n_bricks"]), "checks": int(b["checks"]),
                              "rej": int(b["rejections"]), "fallback": b["fallback"],
                              "gurobi": b["gurobi"], "clip_top1": b["clip_top1"],
                              "margin": float(b["margin"])},
                    "fork": {"k": k, "n_sup": len(pa), "n_nosup": len(pb),
                             "same_cand": same_cand, "verdict_differs": verdict_differs,
                             "why": why, "seed_agree": seed_agree, "seed_shared": len(shared),
                             "seed_total": len(ea),
                             "sup_step_k": [{"try": e["try"], "cand": e["cand"], "res": e["res"]}
                                            for e in sa],
                             "nosup_step_k": [{"try": e["try"], "cand": e["cand"], "res": e["res"]}
                                              for e in sb]},
                    "fm_sup": fm[a["key"]], "fm_nosup": fm[b["key"]],
                    "clip_sup": {"top1": clip[a["key"]]["top1"], "top2": clip[a["key"]]["top2"],
                                 "margin": clip[a["key"]]["margin"]},
                    "clip_nosup": {"top1": clip[b["key"]]["top1"], "top2": clip[b["key"]]["top2"],
                                   "margin": clip[b["key"]]["margin"]},
                    "rej_reasons_sup": dict(Counter(e["res"] for e in ra["log"])),
                    "rej_reasons_nosup": dict(Counter(e["res"] for e in rb["log"])),
                }
                out["pairs"].append(rec)

    P = out["pairs"]
    out["classes"]["c1_sup_ok_nosup_fail"] = [r for r in P if r["sup"]["V"] and not r["nosup"]["V"]]
    out["classes"]["c2_sup_fail_nosup_ok"] = [r for r in P if not r["sup"]["V"] and r["nosup"]["V"]]
    out["classes"]["both_ok"] = [r for r in P if r["sup"]["V"] and r["nosup"]["V"]]
    out["classes"]["both_fail"] = [r for r in P if not r["sup"]["V"] and not r["nosup"]["V"]]
    # class 3: physically valid but semantically wrong, over all 540 outputs
    out["c3"] = [{"key": r["key"], "ckpt": r["ckpt"], "cond": r["cond"], "seed": int(r["seed"]),
                  "prompt": r["prompt"], "label": r["label"], "V": int(r["V"]), "S": int(r["S"]),
                  "clip_top1": r["clip_top1"], "margin": float(r["margin"]),
                  "gurobi": r["gurobi"], "n_bricks": int(r["n_bricks"]),
                  "rej": int(r["rejections"]), "fallback": r["fallback"]}
                 for r in rows if int(r["V"]) == 1 and int(r["S"]) == 0]

    (HERE / "badcase_pairs.json").write_text(json.dumps(out, ensure_ascii=False, indent=1),
                                             encoding="utf-8")

    # ---- console summary -------------------------------------------------
    for name, sel in out["classes"].items():
        print(f"{name:24s} n={len(sel):3d}  ep1={sum(r['ckpt']=='ep1' for r in sel):3d} "
              f"ep5={sum(r['ckpt']=='ep5' for r in sel):3d}")
    print(f"{'c3 valid, wrong label':24s} n={len(out['c3']):3d}")
    print()
    c1 = out["classes"]["c1_sup_ok_nosup_fail"]
    print("class1 clean forks (same candidate, verdict only):",
          sum(r["fork"]["same_cand"] and r["fork"]["verdict_differs"] for r in c1), "/", len(c1))
    print("class1 fork k: median", sorted(r["fork"]["k"] for r in c1)[len(c1) // 2],
          "min", min(r["fork"]["k"] for r in c1), "max", max(r["fork"]["k"] for r in c1))
    print("class1 sup S=1:", [(r["ckpt"], r["seed"], r["label"]) for r in c1 if r["sup"]["S"]])
    print()
    print("all pairs: clean-fork share",
          sum(r["fork"]["same_cand"] and r["fork"]["verdict_differs"] for r in P), "/", len(P))
    print("fork why:", dict(Counter(r["fork"]["why"] for r in P)))
    print("pairs where the nosup run accepted an R2-rejected brick at the fork:",
          sum(any(e["res"] == "unsupported" for e in r["fork"]["sup_step_k"]) for r in P), "/", len(P))
    sa_ = sum(r["fork"]["seed_agree"] for r in P)
    st_ = sum(r["fork"]["seed_shared"] for r in P)
    print(f"per-(step,try) seed agreement between arms: {sa_}/{st_} = {sa_ / st_:.4f}")
    print()
    print("c3 base rates (all 540 rows):")
    allrows = rows
    print("  S=1 overall:", sum(int(r["S"]) for r in allrows), "/", len(allrows))
    print("  top1=tower overall:", sum(r["clip_top1"] == "tower" for r in allrows), "/", len(allrows))
    print("  top1=tower | V=1:", sum(r["clip_top1"] == "tower" and int(r["V"]) for r in allrows),
          "/", sum(int(r["V"]) for r in allrows))
    print("  top1=tower | V=1,S=0:", sum(r["clip_top1"] == "tower" for r in out["c3"]), "/", len(out["c3"]))
    print()
    print("c1 top by k:")
    for r in sorted(c1, key=lambda x: -x["fork"]["k"])[:12]:
        print(f"  {r['ckpt']} s{r['seed']} {r['label']:10s} k={r['fork']['k']:3d} "
              f"sup_bricks={r['sup']['n_bricks']:3d} nosup_bricks={r['nosup']['n_bricks']:3d} "
              f"sup_g={r['sup']['gurobi']:9s} nosup_g={r['nosup']['gurobi']:10s} "
              f"supS={r['sup']['S']} supm={r['sup']['margin']:+.3f}")
    print()
    print("c2 all:")
    for r in out["classes"]["c2_sup_fail_nosup_ok"]:
        print(f"  {r['ckpt']} s{r['seed']} {r['label']:10s} k={r['fork']['k']:3d} "
              f"sup_g={r['sup']['gurobi']:10s} nosup_g={r['nosup']['gurobi']:9s} "
              f"same_cand={r['fork']['same_cand']} vd={r['fork']['verdict_differs']}")
    print()
    print("c3 label -> top1 counts (n=%d):" % len(out["c3"]))
    for lab, c in Counter(r["label"] for r in out["c3"]).most_common():
        tops = Counter(r["clip_top1"] for r in out["c3"] if r["label"] == lab)
        print(f"  {lab:10s} {c:2d}  " + ", ".join(f"{k}:{v}" for k, v in tops.most_common(3)))
    print()
    print("c3 top by margin:")
    for r in sorted(out["c3"], key=lambda x: -x["margin"])[:10]:
        print(f"  {r['ckpt']} {r['cond']:10s} s{r['seed']} {r['label']:10s} -> {r['clip_top1']:10s} "
              f"m={r['margin']:+.3f} n={r['n_bricks']:3d} fb={r['fallback']}")


if __name__ == "__main__":
    main()
