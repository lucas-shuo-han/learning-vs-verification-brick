"""python analyze.py RUN.jsonl [OUT.md]  -> arm table, paired contrasts, mechanism counts."""
import collections
import json
import sys

import numpy as np

rows = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8")]
out = []
P = out.append
ARMS = [a for a in ["N", "R", "H", "S", "G6", "G0", "C", "X", "SG"] if a in rows[0]["arms"]]
n = len(rows)
ix = np.random.default_rng(0).integers(0, n, (10000, n))
clip = {}
try:
    for l in open(sys.argv[1].replace(".jsonl", "_clip.jsonl"), encoding="utf-8"):
        k, v = json.loads(l)
        clip[k] = v
except FileNotFoundError:
    pass


def M(r, a):
    v = r["arms"][a]
    p = v["phys"]
    st = p["verdict"] == "STABLE"
    eos = v["end"] == "eos"
    c = clip.get(f'{r["structure_id"]}|{a}')
    h = 1 + max((int(l.rsplit(",", 1)[1][:-1]) for l in v["bricks"].split("\n") if l), default=-1)
    return {"stable": st, "unstable": p["verdict"] == "UNSTABLE", "indet": p["verdict"] == "INDETERMINATE", "eos": eos,
            "ok": st and eos, "tol0": p.get("v0") == "STABLE" and p["verdict"] != "INDETERMINATE", "conn": bool(p.get("conn")) and p["verdict"] != "INDETERMINATE",
            "size": v["n"] / r["n_ref"], "height": h / r["h_ref"], "props": v["props"], "nreg": v["nreg"],
            "sec": sum((t.get("sec") or 0) for t in []), "clip": None if c is None else c == r["label"],
            "okclip": None if c is None else (st and eos and c == r["label"])}


D = {a: [M(r, a) for r in rows] for a in ARMS}
P(f"# {sys.argv[1]}: {n} prompts\n")
P("| arm | STABLE | UNSTABLE | INDET | EOS | STABLE & EOS | tol=0 stable | connected | median size/ref | median height/ref | mean proposals | regenerations | CLIP top-1 | STABLE&EOS&CLIP |")
P("|---|" + "---|" * 14)
for a in ARMS:
    d = D[a]
    s = lambda k: sum(bool(x[k]) for x in d)
    cl = [x["clip"] for x in d if x["clip"] is not None]
    oc = [x["okclip"] for x in d if x["okclip"] is not None]
    P(f"| {a} | {s('stable')} | {s('unstable')} | {s('indet')} | {s('eos')} | {s('ok')} | {s('tol0')} | {s('conn')} | {np.median([x['size'] for x in d]):.2f} | "
      f"{np.median([x['height'] for x in d]):.2f} | {np.mean([x['props'] for x in d]):.0f} | {sum(x['nreg'] for x in d)} | "
      f"{sum(cl) if cl else '-'}/{len(cl)} | {sum(oc) if oc else '-'}/{len(oc)} |")


def ci(a, b, k):
    d = np.array([float(x[k]) - float(y[k]) for x, y in zip(D[a], D[b])])
    bs = d[ix].mean(1)
    return f"{100 * d.mean():+.1f} [{100 * np.percentile(bs, 2.5):+.1f}, {100 * np.percentile(bs, 97.5):+.1f}]"


P("\n## Paired contrasts (pp, 95% prompt bootstrap)\n")
for a, b, name in [("R", "N", "rejection"), ("H", "R", "heating (de-dup trigger)"), ("S", "H", "support rule"), ("G6", "H", "rollback P-frozen"),
                   ("G6", "X", "rollback vs restart"), ("G0", "G6", "tol 0 vs 1e-6"), ("C", "G6", "graph vs solver"), ("SG", "G6", "support given rollback")]:
    if a in D and b in D:
        P(f"- {name} ({a}-{b}): STABLE {ci(a, b, 'stable')}; STABLE&EOS {ci(a, b, 'ok')}; EOS {ci(a, b, 'eos')}; size ratio {np.median([x['size'] - y['size'] for x, y in zip(D[a], D[b])]):+.2f} (median diff)")

P("\n## Mechanism counts\n")
for a in ("R", "H", "S"):
    if a not in ARMS:
        continue
    st = collections.Counter()
    for r in rows:
        v = r["arms"][a]
        lg = v["log"] or (v["trace"][0]["log"] if v["trace"] else [])
        for e in lg:
            st["steps_with_rejection"] += 1
            st["proposals"] += e["n"]
            for k, c in e["rs"].items():
                st[k] += c
            st["distinct_rejected"] += len(e["rej"])
            st["max_T"] = max(st["max_T"], int(100 * e["T"]))
        st["ends_" + v["end"]] += 1
    P(f"- {a}: {dict(st)}")
for a in ("G6", "G0", "C", "SG", "X"):
    if a not in ARMS:
        continue
    k = collections.Counter()
    for r in rows:
        tr = r["arms"][a]["trace"]
        k["regens"] += len(tr) - 1
        k["prompts_regenerated"] += len(tr) > 1
        k["final_ok"] += tr[-1]["verdict"] == "STABLE" and tr[-1]["end"] == "eos"
        k["cut_bricks"] += sum(t["n"] - t.get("kept", t["n"]) for t in tr[:-1])
        k["first_pass_ok"] += tr[0]["verdict"] == "STABLE" and tr[0]["end"] == "eos"
        k["hit_limit"] += len(tr) == 11
    P(f"- {a}: {dict(k)}")
txt = "\n".join(out)
print(txt)
if len(sys.argv) > 2:
    open(sys.argv[2], "w", encoding="utf-8").write(txt + "\n")
