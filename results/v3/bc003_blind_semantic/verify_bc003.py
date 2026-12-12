"""BC-003 independent verification: quotas, balance, leak-free construction, deliverables."""
from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
BC2B = HERE.parent / "bc002b_prefix_semantics"
fails = []


def check(name, got, want):
    ok = got == want
    print(f"{'PASS' if ok else 'FAIL'}  {name}: got={got!r} want={want!r}")
    if not ok:
        fails.append(name)


MAN = json.load(open(HERE / "sample_manifest.json", encoding="utf-8"))
KEY = json.load(open(HERE / "blind_key.json", encoding="utf-8"))["pairs"]
IDX = json.load(open(HERE / "sheet_index.json", encoding="utf-8"))
S = {json.loads(l)["key"]: json.loads(l) for l in open(BC2B / "samples.jsonl", encoding="utf-8")}
T = [l.rstrip("\n").split("\t") for l in open(BC2B / "prefix_full_semantics.tsv", encoding="utf-8")]
ROWS = {dict(zip(T[0], r))["key"]: dict(zip(T[0], r)) for r in T[1:]}

# ---------------------------------------------------------------- 20 pairs, quotas
check("n_pairs_manifest", len(MAN["picked"]), 20)
check("n_pairs_key", len(KEY), 20)
QUOTA = {(1, 1, 1): 3, (1, 1, 0): 2, (1, 0, 1): 3, (1, 0, 0): 3, (0, 1, 1): 3, (0, 1, 0): 1, (0, 0, 1): 2, (0, 0, 0): 3}
got = Counter(tuple(c["stratum"]) for c in MAN["picked"])
first = {("eval_ruleab_ep5_B50_nosup_s1|c207f87d-f81b-432e-9bbc-1eeda7addfae"): None}
for st, q in QUOTA.items():
    check(f"quota_{st[0]}{st[1]}{st[2]}", got[st], q)
check("quota_total", sum(got.values()), 20)

# strata really are what the manifest says
def iv(x):
    return 1 if str(x).lower() in ("1", "true") else 0


bad = 0
for c in MAN["picked"]:
    r = ROWS[c["key"]]
    want = (iv(r["A_ok"]), iv(r["prefix_correct"]), iv(r["full_correct"]))
    bad += tuple(c["stratum"]) != want
check("stratum_matches_source", bad, 0)

# ---------------------------------------------------------------- sampling rule reproducible
SEED = MAN["seed"]
h = lambda k: hashlib.sha256((SEED + "/" + k).encode()).hexdigest()
strata = {}
for k, r in ROWS.items():
    _pa = BC2B / "renders" / f"{k.replace(chr(124), "__")}__prefix.png"
    _pb = BC2B / "renders" / f"{k.replace(chr(124), "__")}__full.png"
    if hashlib.sha256(_pa.read_bytes()).hexdigest() == hashlib.sha256(_pb.read_bytes()).hexdigest():
        continue
    strata.setdefault((iv(r["A_ok"]), iv(r["prefix_correct"]), iv(r["full_correct"])), []).append(k)
rebuilt, used = [], set()
for st in sorted(QUOTA, reverse=True):
    order = sorted(strata.get(st, []), key=h)
    fresh = [k for k in order if S[k]["prompt_id"] not in used]
    take = fresh[:QUOTA[st]]
    if len(take) < QUOTA[st]:
        take += [k for k in order if k not in take][:QUOTA[st] - len(take)]
    for k in take:
        rebuilt.append(k)
        used.add(S[k]["prompt_id"])
check("rule_reproduced", [c["key"] for c in MAN["picked"]], rebuilt)

# ---------------------------------------------------------------- side assignment + balance
sides = Counter(c["side_A"] for c in MAN["picked"])
check("side_balance_A_full", sides["full"], 10)
check("side_balance_A_prefix", sides["prefix"], 10)
mism = 0
for pid, k in KEY.items():
    man = next(c for c in MAN["picked"] if c["key"] == k["key"])
    mism += (man["side_A"], man["side_B"]) != (k["side_A"], k["side_B"])
    mism += {k["side_A"], k["side_B"]} != {"prefix", "full"}
check("side_key_consistent", mism, 0)

# ---------------------------------------------------------------- renders exist and differ
render_dir = BC2B / "renders"
missing = same = 0
for pid, k in KEY.items():
    pa = render_dir / f"{k['key'].replace('|', '__')}__{k['side_A']}.png"
    pb = render_dir / f"{k['key'].replace('|', '__')}__{k['side_B']}.png"
    if not (pa.exists() and pb.exists()):
        missing += 1
        continue
    same += hashlib.sha256(pa.read_bytes()).hexdigest() == hashlib.sha256(pb.read_bytes()).hexdigest()
check("renders_missing", missing, 0)
check("A_B_images_identical", same, 0)

# ---------------------------------------------------------------- sheets
sheets = sorted((HERE / "REVIEW_SHEETS").glob("sheet_*.png"))
check("n_sheets", len(sheets), 4)
sizes = {im.width: 0 for im in []}
for p in sheets:
    im = Image.open(p)
    check(f"{p.name}_size", list(im.size), IDX["sheets"][int(p.stem.split("_")[1]) - 1]["size"])
check("pairs_per_sheet", [len(x["pairs"]) for x in IDX["sheets"]], [5, 5, 5, 5])
check("sheets_cover_all", sorted(sum([x["pairs"] for x in IDX["sheets"]], [])), [f"P{i:02d}" for i in range(1, 21)])
check("only_pngs_in_review_sheets", sorted(p.suffix for p in (HERE / "REVIEW_SHEETS").iterdir()), [".png"] * 4)

# ---------------------------------------------------------------- leak-free construction
BANNED = ["prefix", "full", "valid", "invalid", "collision", "floating", "unstable",
          "clip", "top1", "rank", "margin", "physical", "gurobi", "suffix"]
leaks = []
for pid, k in KEY.items():
    txt = f'{pid}   prompt: "{k["prompt"]}"'.lower()
    leaks += [(pid, b) for b in BANNED if b in txt]
check("banned_tokens_in_drawn_text", leaks, [])
# t2_sheets.py draws exactly three strings per pair: the "<pid> prompt: ..." header and the letters A / B
src = (HERE / "t2_sheets.py").read_text(encoding="utf-8")
check("n_text_calls", src.count("d.text("), 2)
check("no_other_image_text", src.count("d.multiline_text(") + src.count("d.textbbox("), 0)

# blind key is a separate file and carries what must stay hidden
check("blind_key_separate", (HERE / "blind_key.json").exists(), True)
check("blind_key_has_scores", sum(1 for v in KEY.values() if "prefix_top1" in v and "full_top1" in v), 20)
check("blind_key_has_physics", sum(1 for v in KEY.values() if "prefix_physics" in v and "full_physics" in v), 20)

# ---------------------------------------------------------------- annotation template
lines = (HERE / "ANNOTATION_TEMPLATE.tsv").read_text(encoding="utf-8").rstrip("\n").split("\n")
check("template_rows", len(lines) - 1, 20)
hdr = lines[0].split("\t")
check("template_cols", len(hdr), 6)
filled = sum(1 for ln in lines[1:] if any(c.strip() for c in ln.split("\t")[2:]))
check("template_not_prefilled", filled, 0)
check("template_pairs", [ln.split("\t")[0] for ln in lines[1:]], [f"P{i:02d}" for i in range(1, 21)])

# ---------------------------------------------------------------- deliverables
for f in ["BLIND_REVIEW_PROTOCOL.md", "ANNOTATION_TEMPLATE.tsv", "blind_key.json",
          "sample_manifest.json", "verify_bc003.py", "sheet_index.json"]:
    check(f"exists_{f}", (HERE / f).exists(), True)
check("n_prompts_used", MAN["n_distinct_prompts"], 14)
check("n_prompt_repeats", len(MAN["prompt_repeats"]), 5)
check("amendment_excluded", MAN["amendment_1"]["n_excluded"], 12)
_ident = 0
for k in MAN["amendment_1"]["excluded_keys"]:
    pa = BC2B / "renders" / f"{k.replace(chr(124), "__")}__prefix.png"
    pb = BC2B / "renders" / f"{k.replace(chr(124), "__")}__full.png"
    _ident += hashlib.sha256(pa.read_bytes()).hexdigest() == hashlib.sha256(pb.read_bytes()).hexdigest()
check("exclusions_are_all_identical", _ident, 12)
check("frame_after_exclusion", MAN["amendment_1"]["frame_size_after"], 163)

print()
print("FAILURES:", fails if fails else "none")
sys.exit(1 if fails else 0)
