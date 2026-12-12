"""BC-003 Tasks 2-3: build the blind review sheets.

Each pair shows ONLY: a pair id, the original prompt, one image labelled A and one labelled B
(side assignment already fixed in sample_manifest.json). No physics verdict, no CLIP score,
no "prefix"/"full" wording anywhere on the sheet.
4 sheets x 5 pairs, saved separately (never one huge image).
"""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
BC2B = HERE.parent / "bc002b_prefix_semantics"
OUT = HERE / "REVIEW_SHEETS"
SCALE = 0.42
PAD, HDR = 10, 74

FONT = None
for cand in ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/consola.ttf"):
    if Path(cand).exists():
        FONT = cand
        break


def f(sz):
    return ImageFont.truetype(FONT, sz) if FONT else ImageFont.load_default()


MAN = json.load(open(HERE / "sample_manifest.json", encoding="utf-8"))
KEY = json.load(open(HERE / "blind_key.json", encoding="utf-8"))["pairs"]

BANNED = ["prefix", "full", "valid", "invalid", "collision", "floating", "unstable",
          "clip", "top1", "rank", "margin", "physical"]


def cell(pid):
    k = KEY[pid]
    ims = {}
    for side in ("A", "B"):
        kind = k[f"side_{side}"]
        ims[side] = Image.open(BC2B / "renders" / f"{k['key'].replace('|', '__')}__{kind}.png").convert("RGB")
    w = int(ims["A"].width * SCALE)
    h = int(ims["A"].height * SCALE)
    cw = 2 * w + 3 * PAD
    ch = h + HDR + PAD
    canvas = Image.new("RGB", (cw, ch), (255, 255, 255))
    d = ImageDraw.Draw(canvas)
    prompt = k["prompt"]
    d.text((PAD, 6), f"{pid}   prompt: \"{prompt}\"", font=f(19), fill=(20, 20, 20))
    for i, side in enumerate(("A", "B")):
        x = PAD + i * (w + PAD)
        d.text((x + 4, 36), side, font=f(28), fill=(180, 30, 30) if side == "A" else (30, 60, 180))
        canvas.paste(ims[side].resize((w, h), Image.LANCZOS), (x, HDR - 4))
    return canvas, prompt


def main():
    OUT.mkdir(exist_ok=True)
    pids = [f"P{i:02d}" for i in range(1, 21)]
    # leak guard: the only text drawn on a sheet is "<pid>   prompt: \"<prompt>\""
    for pid in pids:
        txt = f'{pid}   prompt: "{KEY[pid]["prompt"]}"'.lower()
        bad = [b for b in BANNED if b in txt]
        assert not bad, (pid, bad)
    sheets = []
    for s in range(4):
        group = pids[s * 5:(s + 1) * 5]
        cells = [cell(p)[0] for p in group]
        cw = max(c.width for c in cells)
        rows = (len(cells) + 1) // 2
        ch = max(c.height for c in cells)
        sheet = Image.new("RGB", (2 * cw + 3 * 8, rows * ch + (rows - 1) * 8), (235, 235, 238))
        for i, c in enumerate(cells):
            sheet.paste(c, ((i % 2) * (cw + 8), (i // 2) * (ch + 8)))
        p = OUT / f"sheet_{s + 1}.png"
        sheet.save(p)
        sheets.append({"file": str(p.relative_to(HERE)), "pairs": group, "size": list(sheet.size)})

    # annotation template — reviewer fills the four columns per pair
    with open(HERE / "ANNOTATION_TEMPLATE.tsv", "w", encoding="utf-8", newline="") as fh:
        fh.write("\t".join(["pair", "prompt",
                            "q1_better_matches_prompt(A/B/Tie/Neither)",
                            "q2_which_is_recognisable(A/B/Both/Neither/Uncertain)",
                            "q3_missing_key_structure(A/B/Both/Neither/Uncertain)",
                            "notes"]) + "\n")
        for pid in pids:
            fh.write("\t".join([pid, KEY[pid]["prompt"], "", "", "", ""]) + "\n")

    json.dump({"sheets": sheets, "scale": SCALE, "banned_tokens_checked": BANNED},
              open(HERE / "sheet_index.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(sheets, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
