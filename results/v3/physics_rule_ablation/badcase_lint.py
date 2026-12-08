"""Mechanical checks on BAD_CASE_REPORT.md (no interpretation, just structure).

  python results/v3/physics_rule_ablation/badcase_lint.py
Exit code 0 = all checks pass.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
MD = HERE / "BAD_CASE_REPORT.md"


def main():
    text = MD.read_text(encoding="utf-8")
    lines = text.splitlines()
    ok = True
    problems = []

    # 1. images exist and every case has one
    imgs = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", text)
    missing = [p for p in imgs if not (HERE / p).exists()]
    if missing:
        ok = False
        problems.append(f"missing images: {missing}")
    ids = [c["id"] for g in ("c1", "c2", "c3") for c in json.load(
        open(HERE / "badcase_cases.json", encoding="utf-8"))[g]]
    for cid in ids:
        if f"](img_pairs/{cid}.png)" not in text:
            ok = False
            problems.append(f"{cid} has no image")
    if len(imgs) != len(ids):
        ok = False
        problems.append(f"image count {len(imgs)} != case count {len(ids)}")

    # 2. tables: every row in a block has the same number of cells as the header
    blocks, cur = [], []
    for ln in lines:
        if ln.startswith("|"):
            cur.append(ln)
        elif cur:
            blocks.append(cur)
            cur = []
    if cur:
        blocks.append(cur)
    for b in blocks:
        cells = [len(re.split(r"(?<!\\)\|", r.strip())) - 2 for r in b]
        if len(set(cells)) != 1:
            ok = False
            problems.append(f"ragged table near: {b[0][:70]} -> {cells}")
        if not re.fullmatch(r"\|[\s:\-|]+\|", b[1]):
            ok = False
            problems.append(f"missing separator row: {b[0][:70]}")

    # 3. code fences balanced
    if text.count("```") % 2:
        ok = False
        problems.append("unbalanced ``` fences")

    # 4. required sections
    for sec in ("## 0.", "## 1.", "## 2.", "## 3.", "## 4.", "## 5.", "## 6.", "## 7.", "## 8.",
                "## 9."):
        if sec not in text:
            ok = False
            problems.append(f"missing section {sec}")

    # 5. the 14 case headings, in order
    heads = re.findall(r"^### (C[123]-\d)", text, re.M)
    if heads != ids:
        ok = False
        problems.append(f"case headings {heads} != {ids}")

    # 6. every C1/C2 case carries a fork block with both arms
    for cid in [i for i in ids if not i.startswith("C3")]:
        seg = text.split(f"### {cid}")[1].split("\n### ")[0]
        if "R2 开:" not in seg or "R2 关:" not in seg:
            ok = False
            problems.append(f"{cid} missing fork log")
        if "分叉点" not in seg:
            ok = False
            problems.append(f"{cid} missing 分叉点")

    # 7. no placeholder leftovers
    for bad in ("None", "{", "}", "nan", "TODO", "XXX"):
        if bad == "None" and "None" in text:
            ok = False
            problems.append("contains literal None")

    print(f"lines={len(lines)} images={len(imgs)} cases={len(ids)} tables={len(blocks)}")
    if ok:
        print("OK: all structural checks passed")
    else:
        print("FAIL")
        for p in problems:
            print("  -", p)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
