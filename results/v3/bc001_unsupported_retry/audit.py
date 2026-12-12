"""BC-001 Task 1: data audit of the frozen rule-ablation logs.

Re-derives every per-candidate verdict from the accepted-brick prefix (independent replay)
and checks structural integrity of the logs. Writes audit.json.
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict

import bc001_lib as L

rows = L.load()
lab = L.label_map()
out = {}

# ---------------------------------------------------------------- 1. inventory
out["n_files"] = len(L.run_files())
out["n_rows"] = len(rows)
out["per_file"] = {r["_tag"]: 0 for r in rows}
for r in rows:
    out["per_file"][r["_tag"]] += 1
assert all(v == 30 for v in out["per_file"].values()), out["per_file"]

verdict = Counter()
for r in rows:
    for e in r["log"]:
        verdict[e["res"]] += 1
out["verdict_counts"] = dict(verdict)
out["n_candidates_logged"] = sum(verdict.values())
out["n_checks_field"] = sum(r["checks"] for r in rows)

per_tag = {}
for r in rows:
    c = per_tag.setdefault(r["_tag"], Counter())
    for e in r["log"]:
        c[e["res"]] += 1
out["verdict_per_tag"] = {k: dict(v) for k, v in per_tag.items()}

# ---------------------------------------------------------------- 2. full replay
mism = Counter()
examples = []
n_replay = 0
for r in rows:
    sup = "nosup" not in r["_cond"]          # R2 is on for every arm except the nosup ablation
    for i, occ in L.replay_occs(r["log"]):
        e = r["log"][i]
        if e["res"] == "eos":
            continue
        n_replay += 1
        got = "truncated" if e.get("finish") == "length" else (L.local_check(e["cand"], occ, sup)[0] or "ok")
        if got != e["res"]:
            mism[(e["res"], got)] += 1
            if len(examples) < 10:
                examples.append({"tag": r["_tag"], "idx": r["idx"], "step": e["step"], "try": e["try"],
                                 "cand": e["cand"], "logged": e["res"], "replayed": got})
out["replay"] = {"n_replayed": n_replay, "mismatch_total": sum(mism.values()),
                 "mismatch_by_pair": {f"{a}->{b}": c for (a, b), c in mism.items()},
                 "examples": examples}

# ---------------------------------------------------------------- 3. anomalies
anom = Counter()
detail = defaultdict(list)
step_hist = Counter()
try_hist = Counter()
unsup_by_ckpt_seed = Counter()
unsup_by_label = Counter()
unsup_by_idx = Counter()
z0_unsup = 0

for r in rows:
    lab_r = lab.get(r["structure_id"], "?")
    seen = set()
    acc = 0
    prev_step = -1
    for e in r["log"]:
        key = (e["step"], e["try"])
        if key in seen:
            anom["duplicate_step_try"] += 1
            detail["duplicate_step_try"].append([r["_tag"], r["idx"], e["step"], e["try"]])
        seen.add(key)
        if e["step"] < prev_step:
            anom["step_decreases"] += 1
        prev_step = e["step"]
        if e["try"] >= L.R_TRIES:
            anom["try_ge_R"] += 1
        if e["res"] == "ok":
            if e["step"] != acc:
                anom["accept_step_ne_nacc"] += 1
                detail["accept_step_ne_nacc"].append([r["_tag"], r["idx"], e["step"], acc])
            acc += 1
        elif e["res"] == "unsupported":
            hw = L.parse(e["cand"])
            if hw is None:
                anom["unsupported_unparseable"] += 1
            elif hw[4] == 0:
                anom["unsupported_z0"] += 1
                z0_unsup += 1
            step_hist[e["step"]] += 1
            try_hist[e["try"]] += 1
            unsup_by_ckpt_seed[(r["_ckpt"], r["_seed"])] += 1
            unsup_by_label[lab_r] += 1
            unsup_by_idx[r["idx"]] += 1
            if e["step"] >= r["n_bricks"]:
                anom["unsupported_step_ge_nbricks"] += 1
    if r["checks"] != sum(1 for e in r["log"] if e["res"] != "eos"):
        anom["checks_ne_log"] += 1
        detail["checks_ne_log"].append([r["_tag"], r["idx"], r["checks"], len(r["log"])])
    if r["n_bricks"] != acc + r["n_free_lines"]:
        anom["nbricks_ne_acc_plus_free"] += 1
        detail["nbricks_ne_acc_plus_free"].append([r["_tag"], r["idx"], r["n_bricks"], acc, r["n_free_lines"]])
    # try sequence must be 0..k-1 contiguous inside each step
    per = defaultdict(list)
    for e in r["log"]:
        per[e["step"]].append(e["try"])
    for s, ts in per.items():
        if ts != list(range(len(ts))):
            anom["try_not_contiguous"] += 1
            detail["try_not_contiguous"].append([r["_tag"], r["idx"], s, ts])
            break

out["anomalies"] = dict(anom)
out["anomaly_examples"] = {k: v[:8] for k, v in detail.items()}

out["unsupported_by_ckpt_seed"] = {f"{a}_s{b}": c for (a, b), c in sorted(unsup_by_ckpt_seed.items())}
out["unsupported_by_label"] = dict(unsup_by_label.most_common())
out["unsupported_by_idx"] = {str(k): unsup_by_idx[k] for k in sorted(unsup_by_idx)}
out["unsupported_step_hist"] = {str(k): step_hist[k] for k in sorted(step_hist)}
out["unsupported_try_hist"] = {str(k): try_hist[k] for k in sorted(try_hist)}
out["unsupported_z0"] = z0_unsup

# ---------------------------------------------------------------- 4. where can it occur
out["arms_with_unsupported"] = sorted({r["_tag"] for r in rows if any(e["res"] == "unsupported" for e in r["log"])})
out["rows_with_unsupported"] = sum(1 for r in rows if any(e["res"] == "unsupported" for e in r["log"]))
out["rows_total_by_arm"] = dict(Counter(r["_cond"] for r in rows))

# ---------------------------------------------------------------- 5. ends / fallback
out["end_counts"] = dict(Counter(r["end"] for r in rows))
out["fallback_reason_counts"] = dict(Counter(str(r["fallback_reason"]) for r in rows))
out["fallback_by_tag"] = {t: dict(Counter(str(r["fallback_reason"]) for r in rows if r["_tag"] == t))
                         for t in sorted({r["_tag"] for r in rows})}
out["n_free_lines_total"] = sum(r["n_free_lines"] for r in rows)
out["free_lines_in_unsup_arms"] = sum(r["n_free_lines"] for r in rows if r["_ckpt"] and "sup" in r["_cond"] and "nosup" not in r["_cond"])

# ---------------------------------------------------------------- 6. prompt identity
by_idx = defaultdict(set)
for r in rows:
    by_idx[r["idx"]].add(r["structure_id"])
out["prompt_identity_consistent"] = all(len(v) == 1 for v in by_idx.values())
out["n_prompts"] = len(by_idx)

json.dump(out, open(L.OUT / "audit.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print("files", out["n_files"], "rows", out["n_rows"])
print("verdicts", out["verdict_counts"], "sum", out["n_candidates_logged"])
print("checks field sum", out["n_checks_field"])
print("replay", out["replay"]["n_replayed"], "mismatch", out["replay"]["mismatch_total"], out["replay"]["mismatch_by_pair"])
print("anomalies", out["anomalies"])
print("arms with unsupported", out["arms_with_unsupported"])
print("rows with unsupported", out["rows_with_unsupported"])
print("ends", out["end_counts"])
print("fallback", out["fallback_reason_counts"])
print("unsup by ckpt_seed", out["unsupported_by_ckpt_seed"])
print("prompt identity", out["prompt_identity_consistent"], out["n_prompts"])
