"""Prompt sets (deterministic) and the phys gate against EVAL-1."""
import collections
import glob
import json
import random
import datasets
import phys

ROOT = phys.ROOT
CAT = {}
for f in ("p4_val30", "eval90"):
    pass
D = datasets.load_dataset("AvaLovelace/StableText2Brick", cache_dir=ROOT + r"\data\hf_cache")
used = set()
for f in glob.glob(ROOT + r"\data\splits\*.jsonl"):
    for l in open(f, encoding="utf-8"):
        used.add(json.loads(l).get("structure_id"))
import csv
lab = {r["prompt"]: r["label"] for r in csv.DictReader(open(ROOT + r"\results\v3\physics_rule_ablation\per_sample.tsv", encoding="utf-8"), delimiter="\t")}


def rec(r, c=None):
    b = phys.parse(r["bricks"])
    return {"structure_id": r["structure_id"], "object_id": r["object_id"], "category_id": r["category_id"], "caption": r["captions"][0],
            "label": c, "n_ref": len(b), "h_ref": 1 + max(x[4] for x in b)}


te = [r for r in D["test"].remove_columns(["stability_scores"])]
for r in te:
    if r["structure_id"] in lab:
        CAT[r["category_id"]] = lab[r["structure_id"]]
assert len(CAT) == 21, len(CAT)
dev = {json.loads(l)["structure_id"]: json.loads(l) for l in open(ROOT + r"\data\splits\p4_val30.jsonl", encoding="utf-8")}
uo = {r["object_id"] for r in te if r["structure_id"] in used}
d = {r["structure_id"]: r for r in te}
pilot = []
for k, v in list(dev.items())[:10]:
    x = rec(d[k], CAT[d[k]["category_id"]])
    x["caption"] = v["caption"]
    pilot.append(x)


def sample(pool, n, seed, bad_obj):
    rng, out = random.Random(seed), []
    for c in sorted(CAT):
        P = sorted((r for r in pool if r["category_id"] == c and r["object_id"] not in bad_obj), key=lambda r: r["structure_id"])
        rng.shuffle(P)
        seen, k = set(), 0
        for r in P:
            if r["object_id"] in seen or k == n:
                continue
            seen.add(r["object_id"])
            out.append(rec(r, CAT[c]))
            k += 1
    rng.shuffle(out)
    return out


main = sample(te, 3, 20261201, uo)
tr = sample([r for r in D["train"].remove_columns(["stability_scores"])], 2, 7, set())
for n, x in (("pilot", pilot), ("main", main), ("train", tr)):
    with open(n + ".jsonl", "w", encoding="utf-8") as f:
        f.writelines(json.dumps(r) + "\n" for r in x)
    print(n, len(x), collections.Counter(r["label"] for r in x).most_common(22)[-3:], "ref bricks", sorted(r["n_ref"] for r in x)[len(x) // 2])
print("main objects in train prompts", len({r["object_id"] for r in main} & set(D["train"]["object_id"])), "main in used", len({r["structure_id"] for r in main} & used))

if __name__ == "__main__":
    phys._init()
    E = {r["struct_id"]: r for r in map(json.loads, open("../eval1_historical_reevaluation/reevaluation_raw.jsonl", encoding="utf-8"))}
    U = [r for r in map(json.loads, open("../eval1_historical_reevaluation/unique_structures.jsonl", encoding="utf-8")) if r["struct_id"] in E and r["n_bricks"] < 150]
    rng = random.Random(1)
    k = lambda r: (E[r["struct_id"]]["p_frozen_verdict"], E[r["struct_id"]]["p_official_equiv_verdict"])
    S = []
    for g in sorted({k(r) for r in U}):
        S += rng.sample([r for r in U if k(r) == g], 20)
    c = collections.Counter()
    for r in S:
        p = phys.solve(r["canonical_text"])
        c[k(r), p["verdict"] == k(r)[0], p.get("v0") == k(r)[1], p["conn"] == E[r["struct_id"]]["connectivity_ok"]] += 1
    print("gate (group, P-frozen equal, tol0 equal, connectivity equal):")
    for x in c.items():
        print(x)
