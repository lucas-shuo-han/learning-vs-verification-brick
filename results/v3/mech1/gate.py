"""Independent invariants on a run file (geometry re-implemented, not imported from run.py)."""
import json
import re
import sys
from collections import Counter

DIMS = {(1, 1), (1, 2), (1, 4), (1, 6), (1, 8), (2, 2), (2, 4), (2, 6)}
DIMS |= {(b, a) for a, b in DIMS}
P = lambda s: [tuple(map(int, re.fullmatch(r"(\d+)x(\d+) \((\d+),(\d+),(\d+)\)", l).groups())) for l in s.split("\n") if l]
c, bad = Counter(), []
for l in open(sys.argv[1], encoding="utf-8"):
    r = json.loads(l)
    A = r["arms"]
    for a, v in A.items():
        occ, sup = set(), 0
        for h, w, x, y, z in P(v["bricks"]):
            C = {(i, j, z) for i in range(x, x + h) for j in range(y, y + w)}
            ok = (h, w) in DIMS and x + h <= 20 and y + w <= 20 and z < 20 and not C & occ
            s = z == 0 or any((i, j, z - 1) in occ for i, j, _ in C)
            if a != "N" and not ok:
                bad.append((r["structure_id"], a, "illegal"))
            if a in ("S", "SG") and not s:
                bad.append((r["structure_id"], a, "unsupported"))
            occ |= C
        c[a, v["end"], v["phys"]["verdict"]] += 1
        if v["trace"]:
            t = v["trace"]
            if t[0]["bricks"] != A["S" if a == "SG" else "H"]["bricks"]:
                bad.append((r["structure_id"], a, "first pass differs"))
            for p, q in zip(t, t[1:]):
                if q["bricks"].split("\n")[:p["kept"]] != p["bricks"].split("\n")[:p["kept"]]:
                    bad.append((r["structure_id"], a, "kept prefix differs"))
for k in sorted(c):
    print(k, c[k])
print("violations", bad)
