"""Build the single-file blind-review HTML app for BC-003.

Reads the frozen per-side renders from BC-002B, applies ONE square crop box per
pair (so both sides keep identical framing/scale), encodes each side as WebP,
embeds all 40 images as base64 data URIs, and writes a self-contained .html.

No network, no external file references at runtime.
"""
from __future__ import annotations

import base64
import io
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
BC003 = HERE.parent
RENDERS = BC003.parent / "bc002b_prefix_semantics" / "renders"
KEY_PATH = BC003 / "blind_key.json"
TEMPLATE = HERE / "app_template.html"
OUT_HTML = BC003 / "BLIND_REVIEW_APP.html"
OUT_META = HERE / "app_build_meta.json"

SIZE = 800          # square side, px
QUALITY = 82        # WebP quality
PAD = 24            # px of white margin kept around the union content box
BG_THRESHOLD = 250  # channel value below this counts as content


def content_bbox(img: Image.Image) -> tuple[int, int, int, int]:
    a = np.asarray(img.convert("RGB"))
    mask = a.min(axis=2) < BG_THRESHOLD
    ys, xs = np.where(mask)
    if len(xs) == 0:
        return (0, 0, img.width, img.height)
    return (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)


def union_square_box(boxes, w, h, pad=PAD):
    x0 = min(b[0] for b in boxes)
    y0 = min(b[1] for b in boxes)
    x1 = max(b[2] for b in boxes)
    y1 = max(b[3] for b in boxes)
    x0 -= pad; y0 -= pad; x1 += pad; y1 += pad
    side = max(x1 - x0, y1 - y0)
    side = min(side, min(w, h))
    cx = (x0 + x1) // 2
    cy = (y0 + y1) // 2
    left = cx - side // 2
    top = cy - side // 2
    left = max(0, min(left, w - side))
    top = max(0, min(top, h - side))
    return (left, top, left + side, top + side)


def encode(img: Image.Image) -> tuple[str, int]:
    im = img.convert("RGB").resize((SIZE, SIZE), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="WEBP", quality=QUALITY, method=6)
    raw = buf.getvalue()
    b64 = base64.b64encode(raw).decode("ascii")
    return "data:image/webp;base64," + b64, len(raw)


def main() -> int:
    key = json.loads(KEY_PATH.read_text(encoding="utf-8"))
    pairs = key["pairs"]
    order = sorted(pairs, key=lambda p: int(p[1:]))
    assert len(order) == 20, f"expected 20 pairs, got {len(order)}"

    payload, meta = [], []
    total_bytes = 0
    for pid in order:
        rec = pairs[pid]
        stem = rec["key"].replace("|", "__")
        pa = RENDERS / f"{stem}__{rec['side_A']}.png"
        pb = RENDERS / f"{stem}__{rec['side_B']}.png"
        for p in (pa, pb):
            if not p.exists():
                raise SystemExit(f"missing render: {p}")
        ia, ib = Image.open(pa), Image.open(pb)
        box = union_square_box([content_bbox(ia), content_bbox(ib)], ia.width, ia.height)
        da, na = encode(ia.crop(box))
        db, nb = encode(ib.crop(box))
        total_bytes += na + nb
        payload.append({"id": pid, "p": rec["prompt"], "a": da, "b": db})
        meta.append({
            "pair": pid,
            "prompt": rec["prompt"],
            "crop_box": list(box),
            "side_A_file": pa.name,
            "side_B_file": pb.name,
            "webp_bytes": [na, nb],
        })
        print(f"{pid}  box={box}  A={na/1024:.0f}KB  B={nb/1024:.0f}KB")

    tpl = TEMPLATE.read_text(encoding="utf-8")
    if "__PAYLOAD__" not in tpl:
        raise SystemExit("template placeholder __PAYLOAD__ missing")
    html = tpl.replace(
        "__PAYLOAD__",
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
    )
    OUT_HTML.write_text(html, encoding="utf-8")

    b64_bytes = sum(len(p["a"]) + len(p["b"]) for p in payload)
    OUT_META.write_text(json.dumps({
        "size_px": SIZE,
        "webp_quality": QUALITY,
        "pad_px": PAD,
        "bg_threshold": BG_THRESHOLD,
        "crop_rule": "one square box per pair = union of both sides' content bbox + pad, "
                     "translated to stay inside the frame; identical for A and B",
        "n_pairs": len(payload),
        "n_images": 2 * len(payload),
        "webp_total_bytes": total_bytes,
        "base64_chars": b64_bytes,
        "html_bytes": OUT_HTML.stat().st_size,
        "pairs": meta,
    }, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"\nwebp total : {total_bytes/1024/1024:.2f} MB")
    print(f"base64     : {b64_bytes/1024/1024:.2f} MB")
    print(f"html       : {OUT_HTML.stat().st_size/1024/1024:.2f} MB  -> {OUT_HTML}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
