"""BC-002B Task 3: frozen OpenCLIP scoring of the 175 prefix/full pairs.

Identical to results/v3/physics_rule_ablation/render_clip.py::cmd_clip:
ViT-B-32 / laion2b_s34b_b79k, 21 CATS in the same order, 3 templates averaged, 2x2 view crops,
mean cosine over the four views. No calibration, no threshold, no class remapping.
Runs fully offline; if the weights cannot be loaded offline the script exits without downloading.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]

CATS = ["basket", "bed", "bench", "birdhouse", "bookshelf", "bottle", "bowl", "bus", "camera", "car", "chair",
        "guitar", "jar", "mug", "piano", "pot", "sofa", "table", "tower", "train", "vessel"]
T = ["a LEGO model of a {}", "a small brick-built {}", "a toy construction of a {}"]


def main():
    import torch
    import open_clip
    from PIL import Image

    model, _, pre = open_clip.create_model_and_transforms("ViT-B-32", pretrained="laion2b_s34b_b79k")
    model.eval()
    tok = open_clip.get_tokenizer("ViT-B-32")
    with torch.no_grad():
        te = []
        for c in CATS:
            e = model.encode_text(tok([t.format(c) for t in T]))
            e = e / e.norm(dim=-1, keepdim=True)
            e = e.mean(0)
            te.append(e / e.norm())
        te = torch.stack(te)

    samples = [json.loads(l) for l in open(HERE / "samples.jsonl", encoding="utf-8")]
    out = {}
    for n, s in enumerate(samples):
        for kind in ("prefix", "full"):
            p = HERE / "renders" / f"{s['key'].replace('|', '__')}__{kind}.png"
            im = Image.open(p).convert("RGB")
            W, H = im.size
            views = [im.crop((x, y, x + W // 2, y + H // 2)) for y in (0, H // 2) for x in (0, W // 2)]
            with torch.no_grad():
                ie = model.encode_image(torch.stack([pre(v) for v in views]))
                ie = ie / ie.norm(dim=-1, keepdim=True)
                sc = (ie @ te.T).mean(0)
            order = sc.argsort(descending=True).tolist()
            rank = order.index(CATS.index(s["label"])) + 1
            out[f"{s['key']}|{kind}"] = {
                "top1": CATS[order[0]], "top2": CATS[order[1]], "rank_true": rank,
                "score1": float(sc[order[0]]),
                "margin": float(sc[CATS.index(s["label"])] - max(
                    float(sc[i]) for i in range(len(CATS)) if CATS[i] != s["label"])),
                "scores": [round(float(v), 5) for v in sc],
                "order": [CATS[i] for i in order],
            }
        if n % 25 == 0:
            print(n, flush=True)
    json.dump(out, open(HERE / "clip_raw.json", "w", encoding="utf-8"))
    print("done", len(out))


if __name__ == "__main__":
    main()
