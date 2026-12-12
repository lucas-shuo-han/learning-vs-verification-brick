# -*- coding: utf-8 -*-
"""S14: within-category spread figure -- evaluated reference + 4 same-category exemplars."""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont

ROOT = (__import__("os").environ.get("BRICK_ROOT", __import__("os").getcwd()) + "")
V3 = os.path.join(ROOT, "results", "v3")
BC3 = os.path.join(V3, "bc003_blind_semantic")
DIAG = os.path.join(BC3, "diag")
sys.path.insert(0, os.path.join(V3, "bc002_fallback_audit"))
import bc002_lib as L  # noqa: E402

REFS = json.load(open(os.path.join(DIAG, "refs.json"), encoding="utf-8"))
SPREAD = json.load(open(os.path.join(DIAG, "category_spread.json"), encoding="utf-8"))
BK = json.load(open(os.path.join(BC3, "blind_key.json"), encoding="utf-8"))["pairs"]

CN = "C:/Windows/Fonts/msyh.ttc"
CNB = "C:/Windows/Fonts/msyhbd.ttc"
EN = "C:/Windows/Fonts/arialbd.ttf"
f_title = ImageFont.truetype(CNB, 30)
f_row = ImageFont.truetype(EN, 26)
f_lab = ImageFont.truetype(EN, 19)
f_sub = ImageFont.truetype(EN, 18)
f_note = ImageFont.truetype(CN, 23)

TILE, HDR, FOOT, PAD, LW = 400, 38, 34, 10, 300
ROWS = [("P04", "03593526", "jar"), ("P05", "04460130", "tower"), ("P09", "02924116", "bus")]
NOTE = {
    "jar": "数据集中 74 个 jar：zmax 恒为 17（p10=p50=p90=17），砖数 115/198/366",
    "tower": "23 个 tower：zmax 恒为 17，砖数 69/104/292",
    "bus": "161 个 bus：zmax 3/5/7，深度恒为 18，砖数 36/66/96",
}


def geom(text):
    zs, n = [], 0
    for c in text.split("\n"):
        hw = L.parse(c)
        if hw:
            n += 1; zs.append(hw[4])
    return n, (max(zs) if zs else 0)


W = PAD + LW + 5 * (TILE + PAD)
H = 108 + len(ROWS) * (HDR + TILE + FOOT + PAD) + 10
canvas = Image.new("RGB", (W, H), "white")
d = ImageDraw.Draw(canvas)
d.text((PAD, 8), "Fig 3  What one category looks like inside the dataset", font=f_title, fill="black")
d.text((PAD, 48), "Leftmost tile = the reference the evaluated caption describes. Next four = same-category exemplars, "
                  "first four in file order (not cherry-picked).", font=f_sub, fill=(80, 80, 80))
d.text((PAD, 70), "Every tile is drawn by the same frozen renderer at the same 0..20 world scale, so sizes are comparable across tiles.",
       font=f_sub, fill=(80, 80, 80))
y = 108
for pid, cid, name in ROWS:
    b = BK[pid]
    sid = b["key"].split("|")[1]
    d.text((PAD, y + 2), f"{pid}  {name}", font=f_row, fill=(20, 20, 20))
    d.text((PAD, y + 32), b["prompt"][:26], font=f_lab, fill=(60, 60, 60))
    d.text((PAD, y + 54), f"asked caption", font=f_lab, fill=(120, 120, 120))
    tiles = [(os.path.join(DIAG, "refs_render", sid + ".png"), REFS["pairs"][sid]["bricks"], "REF of " + pid, (30, 60, 160))]
    for r in REFS["exemplars"][cid][:4]:
        tiles.append((os.path.join(DIAG, "ex_render", cid, r["structure_id"] + ".png"), r["bricks"], "exemplar", (90, 90, 90)))
    x = PAD + LW
    for src, bricks, tag, col2 in tiles:
        n, z = geom(bricks)
        im = Image.open(src).convert("RGB").resize((TILE, TILE), Image.LANCZOS)
        canvas.paste(im, (x, y + HDR))
        d.text((x + 2, y + 8), f"{tag} \u00b7 {n} bricks \u00b7 {z} levels", font=f_lab, fill=col2)
        x += TILE + PAD
    d.line([PAD, y + HDR + TILE + 2, W - PAD, y + HDR + TILE + 2], fill=(200, 200, 200))
    d.text((PAD, y + HDR + TILE + 5), NOTE[name], font=f_note, fill=(130, 0, 0))
    y += HDR + TILE + FOOT + PAD
canvas.save(os.path.join(DIAG, "fig3_category_spread.png"), quality=92)
print("wrote fig3", canvas.size)
