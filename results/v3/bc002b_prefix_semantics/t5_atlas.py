"""BC-002B Task 5: paired bad-case atlas with a pre-fixed, reproducible selection rule.

Strata = (prefix physically valid?, prefix semantic correct?, full semantic correct?), 8 cells.
Within a cell take the 2 samples with the smallest sha256(key) and nothing else.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ATL = HERE / "BAD_CASE_ATLAS"
REN = HERE / "renders"
S = {json.loads(l)["key"]: json.loads(l) for l in open(HERE / "samples.jsonl", encoding="utf-8")}
T = [l.rstrip("\n").split("\t") for l in open(HERE / "prefix_full_semantics.tsv", encoding="utf-8")]
HDR = T[0]
ROWS = {dict(zip(HDR, r))["key"]: dict(zip(HDR, r)) for r in T[1:]}

FONT = None
for cand in ("C:/Windows/Fonts/consola.ttf", "C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/segoeui.ttf"):
    if Path(cand).exists():
        FONT = cand
        break


def f(sz):
    return ImageFont.truetype(FONT, sz) if FONT else ImageFont.load_default()


def h(k):
    return hashlib.sha256(k.encode()).hexdigest()


def iv(x):
    return 1 if str(x).lower() in ("1", "true") else 0


def pick():
    strata = {}
    for k, r in ROWS.items():
        key = (iv(r["A_ok"]), iv(r["prefix_correct"]), iv(r["full_correct"]))
        strata.setdefault(key, []).append(k)
    chosen = []
    for key in sorted(strata):
        for k in sorted(strata[key], key=h)[:2]:
            chosen.append((key, k))
    return chosen, {k: len(v) for k, v in sorted(strata.items())}


def pair_image(kind_key, row):
    p = Image.open(REN / f"{kind_key.replace('|', '__')}__prefix.png").convert("RGB")
    fpath = Image.open(REN / f"{kind_key.replace('|', '__')}__full.png").convert("RGB")
    W, H = p.size
    top = 190
    canvas = Image.new("RGB", (2 * W + 24, H + top), (18, 18, 20))
    d = ImageDraw.Draw(canvas)
    canvas.paste(p, (0, top))
    canvas.paste(fpath, (W + 24, top))
    d.text((12, 8), "PREFIX-ONLY", font=f(30), fill=(120, 220, 140))
    d.text((W + 36, 8), "FULL (prefix + unchecked fallback)", font=f(30), fill=(240, 140, 130))
    lines = [
        f'prompt: "{S[kind_key]["caption"]}"   true label: {row["label"]}',
        f'physics   prefix={ "valid" if iv(row["A_ok"]) else "invalid ("+row["A_fail"]+")" }'
        f'   full={ "valid" if iv(row["B_ok"]) else "invalid ("+row["B_fail"]+")" }',
        f'semantics prefix top1={row["prefix_top1"]} rank={row["prefix_rank"]} margin={float(row["prefix_margin"]):+.4f}'
        f'   |   full top1={row["full_top1"]} rank={row["full_rank"]} margin={float(row["full_margin"]):+.4f}',
        f'bricks    prefix={row["prefix_n"]}   fallback suffix={row["suffix_n"]}   ({row["ckpt"]} seed {row["seed"]})',
    ]
    for i, t in enumerate(lines):
        d.text((12, 56 + i * 33), t, font=f(23), fill=(225, 225, 230))
    return canvas


def contact_sheet(pairs, path, cols=2, scale=0.5):
    ims = [pair_image(k, ROWS[k]) for _, k in pairs]
    ims = [im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS) for im in ims]
    w, hh = ims[0].size
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w + (cols - 1) * 8, rows * hh + (rows - 1) * 8), (10, 10, 12))
    for i, im in enumerate(ims):
        sheet.paste(im, ((i % cols) * (w + 8), (i // cols) * (hh + 8)))
    sheet.save(path)


def main():
    (ATL / "pairs").mkdir(parents=True, exist_ok=True)
    chosen, strata = pick()
    for (skey, k) in chosen:
        im = pair_image(k, ROWS[k])
        im.save(ATL / "pairs" / f"P{skey[0]}{skey[1]}F{skey[2]}__{k.replace('|', '__')}.png")
    for i in range(0, len(chosen), 4):
        contact_sheet(chosen[i:i + 4], ATL / f"sheet_{i//4 + 1}.png")
    meta = {"rule": "stratum=(prefix_valid, prefix_correct, full_correct); 2 smallest sha256(key) per stratum",
            "n_chosen": len(chosen), "strata_counts": {str(k): v for k, v in strata.items()},
            "chosen": [{"stratum": list(k), "key": kk, "label": ROWS[kk]["label"],
                        "prefix_top1": ROWS[kk]["prefix_top1"], "full_top1": ROWS[kk]["full_top1"]}
                       for k, kk in chosen]}
    json.dump(meta, open(ATL / "atlas_meta.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(meta["strata_counts"], indent=1))
    print("chosen", len(chosen), "sheets", (len(chosen) + 3) // 4)
    for c in meta["chosen"]:
        print("  ", c["stratum"], c["label"], c["prefix_top1"], "->", c["full_top1"])


if __name__ == "__main__":
    main()
