"""EXP-WO-001 step 1 (CPU): freeze the fixed-prefix manifest.

Source: StableText2Brick official *test* split (held out; SFT used train only). All dataset structures are
stable by construction; we additionally re-run the project connectivity checker (no Gurobi) and record it.

Per structure (dataset order, caption index 0 as in brickexp.data):
  Type A position j: gold brick j passes brick_reject.local_check(line, occ(prefix<j), support=True)
  Type B position j: local_check returns exactly "unsupported" (fails only R2)
Exclusions: j == 0 (empty prefix), j == n-1 (gold continuation is EOS not "\n"), n_bricks > 300 (prompt cap,
keeps sequences within the SFT max_len), structures with no Type B position.
Design: one matched A/B pair per structure. B is drawn uniformly from the structure's Type B positions;
A is the Type A position in the same z-layer closest in index to B (fallback: closest index overall).
Structures are sampled stratified by category (round-robin over the 21 categories, seeded shuffle within).
Pilot = first 30 structures of the main ordering (a subset of main, used only for cost/implementation checks).

  python results/exp_wo001/prep_prefixes.py
"""
import collections
import hashlib
import json
import os
import random
import sys
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from brickexp.brick_reject import local_check  # noqa: E402
from brickexp.data import load_split  # noqa: E402

SEED = 20261211
N_MAIN_STRUCT = 300   # -> 600 prefixes
N_PILOT_STRUCT = 30   # -> 60 prefixes
MAX_BRICKS = 300
OUT = Path(__file__).resolve().parent / "manifest"


def positions(lines):
    occ, typ = set(), []
    for line in lines:
        err, cells = local_check(line, occ, True)
        if err is None:
            typ.append("A")
        elif err == "unsupported":
            typ.append("B")
            _, cells = local_check(line, occ, False)
        else:
            typ.append("X:" + err)  # never expected for gold data; recorded
        if cells:
            occ |= cells
    return typ


def main():
    from brickexp.checker import check
    rng = random.Random(SEED)
    recs = sorted(load_split("test"), key=lambda r: r["structure_id"])
    by_cat = collections.defaultdict(list)
    stats = collections.Counter()
    for r in recs:
        lines = [l.strip() for l in r["bricks"].splitlines() if l.strip()]
        stats["structures"] += 1
        if len(lines) > MAX_BRICKS:
            stats["excl_too_long"] += 1
            continue
        typ = positions(lines)
        if any(t.startswith("X") for t in typ):
            stats["excl_gold_r1_fail"] += 1
            continue
        B = [j for j in range(1, len(lines) - 1) if typ[j] == "B"]
        if not B:
            stats["excl_no_typeB"] += 1
            continue
        by_cat[r["category_id"]].append((r, lines, typ))
    for c in by_cat:
        rng.shuffle(by_cat[c])
    cats = sorted(by_cat)
    order, k = [], 0
    while len(order) < N_MAIN_STRUCT and any(by_cat[c] for c in cats):
        c = cats[k % len(cats)]; k += 1
        if by_cat[c]:
            order.append(by_cat[c].pop())
    rows, glob_fail = [], 0
    for si, (r, lines, typ) in enumerate(order):
        n = len(lines)
        B = [j for j in range(1, n - 1) if typ[j] == "B"]
        A = [j for j in range(1, n - 1) if typ[j] == "A"]
        jb = rng.choice(B)
        zb = int(lines[jb].split(",")[-1].rstrip(")"))
        same_z = [j for j in A if int(lines[j].split(",")[-1].rstrip(")")) == zb]
        pool = same_z or A
        ja = min(pool, key=lambda j: (abs(j - jb), j))
        cr = check("\n".join(lines), use_gurobi=False)
        glob_fail += not cr.ok
        for t, j in (("A", ja), ("B", jb)):
            z = int(lines[j].split(",")[-1].rstrip(")"))
            pid = hashlib.sha256(f"{r['structure_id']}/{j}".encode()).hexdigest()[:12]
            rows.append({"prefix_id": pid, "structure_id": r["structure_id"], "cluster": r["structure_id"],
                         "category_id": r["category_id"], "caption": r["caption"], "type": t, "pos": j,
                         "n_bricks": n, "rel_pos": round(j / n, 4), "z": z,
                         "max_z": max(int(l.split(",")[-1].rstrip(")")) for l in lines),
                         "same_z_match": bool(same_z) if t == "A" else None,
                         "n_typeB_in_struct": len(B), "prefix": lines[:j], "target": lines[j],
                         "global_connectivity_ok": bool(cr.ok), "struct_rank": si,
                         "pilot": si < N_PILOT_STRUCT})
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "prefixes_main.jsonl", "w", encoding="utf-8") as f:
        for x in rows:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    with open(OUT / "prefixes_pilot.jsonl", "w", encoding="utf-8") as f:
        for x in rows:
            if x["pilot"]:
                f.write(json.dumps(x, ensure_ascii=False) + "\n")
    def summ(xs):
        out = {"n_prefixes": len(xs), "n_structures": len({x["structure_id"] for x in xs}),
               "by_type": dict(collections.Counter(x["type"] for x in xs)),
               "by_category": dict(sorted(collections.Counter(x["category_id"] for x in xs).items())),
               "n_categories": len({x["category_id"] for x in xs})}
        for t in "AB":
            ys = [x for x in xs if x["type"] == t]
            if ys:
                med = lambda k: sorted(y[k] for y in ys)[len(ys) // 2]
                out[f"type{t}_median"] = {k: med(k) for k in ("pos", "rel_pos", "z", "n_bricks")}
                out[f"type{t}_mean_rel_pos"] = round(sum(y["rel_pos"] for y in ys) / len(ys), 4)
                out[f"type{t}_mean_z"] = round(sum(y["z"] for y in ys) / len(ys), 3)
        out["A_same_z_match_share"] = round(sum(bool(x["same_z_match"]) for x in xs if x["type"] == "A")
                                            / max(1, sum(x["type"] == "A" for x in xs)), 4)
        return out
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    meta = {"seed": SEED, "source": "AvaLovelace/StableText2Brick split=test (caption index 0)",
            "filter_stats": dict(stats), "eligible_by_category": {c: len(by_cat[c]) + sum(
                1 for o in order if o[0]["category_id"] == c) for c in cats},
            "global_connectivity_fail_structures": glob_fail,
            "main": summ(rows), "pilot": summ([x for x in rows if x["pilot"]]),
            "sha256": {p.name: sha(p) for p in (OUT / "prefixes_main.jsonl", OUT / "prefixes_pilot.jsonl")}}
    (OUT / "manifest_meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print(json.dumps({k: meta[k] for k in ("filter_stats", "global_connectivity_fail_structures")}, indent=1))
    print(json.dumps(meta["main"], indent=1)); print(json.dumps(meta["pilot"]["by_type"]))


if __name__ == "__main__":
    main()
