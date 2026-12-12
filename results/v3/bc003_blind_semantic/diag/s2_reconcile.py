# -*- coding: utf-8 -*-
"""S2: reconcile prefix_n between run log, samples.jsonl, blind_key for the 9 observed pairs."""
import json, os

V3 = (__import__("os").environ.get("BRICK_ROOT", __import__("os").getcwd()) + "/results/v3")
BC3 = os.path.join(V3, "bc003_blind_semantic")
BK = json.load(open(os.path.join(BC3, "blind_key.json"), encoding="utf-8"))["pairs"]

samples = {}
for l in open(os.path.join(V3, "bc002b_prefix_semantics", "samples.jsonl"), encoding="utf-8"):
    d = json.loads(l)
    samples[d["key"]] = d
print("samples keys:", len(samples))

runs = {}
for fn in os.listdir(os.path.join(V3, "physics_rule_ablation", "runs")):
    tag = fn.replace("eval_ruleab_", "").replace(".jsonl", "")
    for l in open(os.path.join(V3, "physics_rule_ablation", "runs", fn), encoding="utf-8"):
        if not l.strip():
            continue
        r = json.loads(l)
        runs[(tag, r["structure_id"])] = r

print(f"{'pid':4} {'sideA':7} {'sideB':7} {'bk_pre':6} {'bk_suf':6} {'smp_pre':7} {'smp_suf':7} "
      f"{'fb_step':7} {'n_free':6} {'n_brick':7} {'chk':4} {'log':4} {'ok':3} {'fb_reason':12} {'final_fail'}")
for pid in sorted(BK):
    b = BK[pid]
    tag, sid = b["key"].split("|")
    tag = tag.replace("eval_ruleab_", "")
    r = runs.get((tag, sid))
    s = samples.get(b["key"])
    if r is None:
        print(pid, "RUN MISSING")
        continue
    ok = sum(1 for e in r["log"] if e["res"] == "ok")
    print(f"{pid:4} {b['side_A']:7} {b['side_B']:7} {b['prefix_n']:6} {b['suffix_n']:6} "
          f"{(s['prefix_n'] if s else -1):7} {(s['suffix_n'] if s else -1):7} "
          f"{r['fallback_step']:7} {r['n_free_lines']:6} {r['n_bricks']:7} {r['checks']:4} {len(r['log']):4} {ok:3} "
          f"{r.get('fallback_reason',''):12} {r.get('final_failure','')}")
