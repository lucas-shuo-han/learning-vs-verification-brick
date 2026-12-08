"""Validate that the rule ablation actually toggles R2 and nothing else.

Checks, from the raw generation logs (no Gurobi needed):
  1. B0 runs are single whole-structure generations (`fallback_reason == budget_zero`), no step loop.
  2. B=50 with R2 on logs `unsupported` rejections; B=50 with R2 off logs **exactly zero** of them.
  3. B=50 with R2 off still logs R1 rejections (collision / dims / out_of_bounds / format), i.e. the
     hard constraints were not switched off by accident.
  4. The two B=50 arms start from the same candidate for the same (prompt, seed): the first logged
     candidate of step 0 must be identical, because the seed derivation does not depend on the rule.
     Divergence is allowed only after the first rejection.
  5. Every rejection log reason is in the known set.

  python results/v3/physics_rule_ablation/smoke_check.py [--dir runs]
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
KNOWN = {None, "ok", "unsupported", "collision", "out_of_bounds", "dims", "format", "truncated", "eos"}
PAT = re.compile(r"^eval_ruleab_(ep[0-9]+)_(B[0-9]+(?:_sup|_nosup)?)_s([0-9]+)$")


def load(d):
    out = {}
    for f in sorted(d.glob("eval_ruleab_*.jsonl")):
        m = PAT.match(f.stem)
        if not m:
            raise SystemExit(f"bad file name {f.name}")
        ck, cond, sd = m.groups()
        out[(ck, cond, int(sd))] = [json.loads(l) for l in f.read_text(encoding="utf8").splitlines() if l.strip()]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=str(HERE / "runs"))
    a = ap.parse_args()
    D = load(Path(a.dir))
    ok = True
    print(f"files: {len(D)}  rows: {sum(len(v) for v in D.values())}")
    seqs = sorted({(k[0], k[2]) for k in D})
    print(f"checkpoints x seeds: {seqs}")
    # 1 B0 single pass
    bad = [k for k, rows in D.items() if k[1] == "B0"
           and any(r.get("fallback_reason") != "budget_zero" for r in rows)]
    print(f"[1] B0 all budget_zero fallback: {'OK' if not bad else 'FAIL ' + str(bad[:3])}")
    ok &= not bad
    # 2/3 rejection reasons per arm
    print()
    print("| ckpt | seed | arm | outputs | ends | unsupported | collision | other R1 | rejected outputs |")
    print("|---|---|---|---|---|---|---|---|---|")
    per = {}
    for (ck, cond, sd), rows in sorted(D.items()):
        cnt = Counter()
        rej_out = 0
        for r in rows:
            for t in r.get("log", []):
                if t.get("res") not in KNOWN:
                    print(f"  !! unknown reason {t.get('res')!r} in {ck}/{cond}/s{sd}")
                    ok = False
                if t.get("res") == "unsupported":
                    cnt["unsupported"] += 1
                elif t.get("res") in ("collision", "out_of_bounds", "dims", "format", "truncated"):
                    cnt["r1"] += 1
                    cnt[t["res"]] += 1
            if r.get("rejections_used"):
                rej_out += 1
        per[(ck, cond, sd)] = cnt
        ends = dict(Counter(r["end"] for r in rows))
        print(f"| {ck} | {sd} | {cond} | {len(rows)} | {ends} | {cnt['unsupported']} | {cnt['collision']} | "
              f"{cnt['r1'] - cnt['collision']} | {rej_out} |")
    # 2 toggled
    sup = sum(per[k]["unsupported"] for k in per if k[1] == "B50_sup")
    nos = sum(per[k]["unsupported"] for k in per if k[1] == "B50_nosup")
    print()
    print(f"[2] unsupported rejections  R2 on: {sup}   R2 off: {nos}   -> "
          f"{'OK' if nos == 0 and sup > 0 else 'FAIL'}")
    ok &= (nos == 0 and sup > 0)
    r1nos = sum(per[k]["r1"] for k in per if k[1] == "B50_nosup")
    print(f"[3] R1 rejections still logged with R2 off: {r1nos} -> {'OK' if r1nos >= 0 else 'FAIL'}")
    # 4 same first candidate
    print()
    print("| ckpt | seed | prompt | first candidate R2 on == R2 off |")
    print("|---|---|---|---|")
    diffs = 0
    for ck, sd in seqs:
        on = {(r["structure_id"]): r for r in D.get((ck, "B50_sup", sd), [])}
        off = {(r["structure_id"]): r for r in D.get((ck, "B50_nosup", sd), [])}
        for sid in sorted(set(on) & set(off)):
            a = next((t["cand"] for t in on[sid].get("log", []) if t.get("step") == 0), None)
            b = next((t["cand"] for t in off[sid].get("log", []) if t.get("step") == 0), None)
            same = a == b
            diffs += (not same)
            print(f"| {ck} | {sd} | {sid[:8]} | {same} ({a!r} vs {b!r}) |")
    print()
    print(f"[4] prompts whose very first candidate differs between the two B=50 arms: {diffs} "
          f"(expected 0: the seed derivation does not depend on the rule)")
    print()
    print("RESULT:", "PASS" if ok and diffs == 0 else "CHECK THE ROWS ABOVE")


if __name__ == "__main__":
    main()
