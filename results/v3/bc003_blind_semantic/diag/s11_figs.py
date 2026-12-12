# -*- coding: utf-8 -*-
"""S11: build the diagnostic figures (A | B | dataset reference, with the human's verbatim note)."""
import json, os
from PIL import Image, ImageDraw, ImageFont

ROOT = (__import__("os").environ.get("BRICK_ROOT", __import__("os").getcwd()) + "")
BC3 = os.path.join(ROOT, r"results\v3\bc003_blind_semantic")
DIAG = os.path.join(BC3, "diag")
REND = os.path.join(ROOT, r"results\v3\bc002b_prefix_semantics\renders")
REFR = os.path.join(DIAG, "refs_render")
BK = json.load(open(os.path.join(BC3, "blind_key.json"), encoding="utf-8"))["pairs"]
TRAJ = json.load(open(os.path.join(DIAG, "traj.json"), encoding="utf-8"))

CN = "C:/Windows/Fonts/msyh.ttc"
CNB = "C:/Windows/Fonts/msyhbd.ttc"
EN = "C:/Windows/Fonts/arialbd.ttf"
f_title = ImageFont.truetype(CNB, 30)
f_pid = ImageFont.truetype(EN, 30)
f_prompt = ImageFont.truetype(EN, 20)
f_lab = ImageFont.truetype(EN, 21)
f_note = ImageFont.truetype(CN, 26)
f_sub = ImageFont.truetype(EN, 19)

TILE, HDR, FOOT, PAD, LW = 460, 44, 36, 12, 380
NOTES = {
    "P02": "\u53ea\u6709 B \u7b26\u5408\u63cf\u8ff0\uff0cA \u7f3a\u5931\u684c\u9762\u3002",
    "P03": "B \u660e\u663e\u4f18\u4e8e A\uff0cA \u7f3a\u5931\u5173\u952e\u7ed3\u6784\u3002",
    "P06": "\u53ea\u6709 A \u53ef\u4ee5\u8fa8\u8ba4\uff0cB \u57fa\u672c\u65e0\u6cd5\u8fa8\u8ba4\u3002",
    "P07": "B \u52c9\u5f3a\u53ef\u4ee5\u8fa8\u8ba4\u4e3a\u6c7d\u8f66\uff0cA \u65e0\u6cd5\u8fa8\u8ba4\u4e14\u53ea\u6709\u4e00\u4e2a\u8f6e\u5b50\u3002",
    "P04": "\u4e24\u4fa7\u5747\u4e0d\u50cf\u7f50\u5b50\uff1b\u9898\u76ee\u63cf\u8ff0\u8fc7\u4e8e\u62bd\u8c61\uff0c\u5b58\u5728\u5f88\u5927\u7684\u4e3b\u89c2\u89e3\u91ca\u7a7a\u95f4\u3002",
    "P05": "\u4e24\u4fa7\u5747\u65e0\u6cd5\u8fa8\u8ba4\u4e3a\u5854\u3002",
    "P09": "\u4e24\u4fa7\u5747\u4e0d\u50cf\u5df4\u58eb\uff0c\u8bc4\u5ba1\u8005\u8ba4\u4e3a\u9898\u76ee\u8bbe\u8ba1\u672c\u8eab\u5b58\u5728\u95ee\u9898\u3002",
}
NOTE_PREFIX = "\u4eba\u5de5\uff08\u539f\u8bdd\uff09\uff1a"


def render_path(pid, side):
    b = BK[pid]
    tag, sid = b["key"].split("|")
    return os.path.join(REND, f"{tag}__{sid}__{b['side_' + side]}.png")


def build(pids, out, title, subs):
    W = PAD + LW + 3 * (TILE + PAD)
    H = 104 + len(pids) * (HDR + TILE + FOOT + PAD) + 10
    canvas = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(canvas)
    d.text((PAD, 8), title, font=f_title, fill="black")
    for i, s in enumerate(subs):
        d.text((PAD, 44 + 24 * i), s, font=f_sub, fill=(80, 80, 80))
    y = 104
    for pid in pids:
        b = BK[pid]
        t = TRAJ[pid]
        d.text((PAD, y - 2), pid, font=f_pid, fill=(20, 20, 20))
        d.text((PAD, y + 30), b["prompt"][:31], font=f_prompt, fill=(60, 60, 60))
        x = PAD + LW
        for col in ("A", "B", "REF"):
            if col in ("A", "B"):
                src = render_path(pid, col)
                st = b["side_" + col]
                nb = b["prefix_n"] if st == "prefix" else b["prefix_n"] + b["suffix_n"]
                phys = b["prefix_physics"] if st == "prefix" else b["full_physics"]
                lab = f"{col} = {st} \u00b7 {nb} bricks \u00b7 {phys}"
                col2 = (0, 120, 0) if phys == "valid" else (175, 25, 25)
            else:
                src = os.path.join(REFR, b["key"].split("|")[1] + ".png")
                lab = f"REF = dataset \u00b7 {t['ref_n_bricks']} bricks"
                col2 = (30, 60, 160)
            im = Image.open(src).convert("RGB").resize((TILE, TILE), Image.LANCZOS)
            canvas.paste(im, (x, y + HDR))
            d.text((x + 2, y + 10), lab, font=f_lab, fill=col2)
            x += TILE + PAD
        d.line([PAD, y + HDR + TILE + 2, W - PAD, y + HDR + TILE + 2], fill=(200, 200, 200))
        d.text((PAD, y + HDR + TILE + 6), NOTE_PREFIX + NOTES[pid], font=f_note, fill=(130, 0, 0))
        y += HDR + TILE + FOOT + PAD
    canvas.save(out, quality=92)
    print("wrote", out, canvas.size)


build(["P02", "P03", "P06", "P07"],
      os.path.join(DIAG, "fig1_missing_structure.png"),
      "Fig 1  Where the missing part went",
      ["A / B are the two sides the reviewer saw (now decoded); REF is the dataset structure the caption describes.",
       "In all four rows: the prefix-only side is incomplete but physically valid; the full side is completed by the unchecked fallback and is invalid."])

build(["P04", "P05", "P09"],
      os.path.join(DIAG, "fig2_prompt_ceiling.png"),
      "Fig 2  The three prompt-side cases: what the task actually asks for",
      ["REF is what the caption was written for. Compare its size and height with where the generator stopped.",
       "P04 jar: REF 269 bricks / 18 levels.  P05 tower: REF 66 bricks / 18 levels.  P09 bus: REF 79 bricks / 6 levels, 5 wide x 18 deep."])

