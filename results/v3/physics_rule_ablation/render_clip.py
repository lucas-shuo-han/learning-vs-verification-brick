"""Render + frozen-OpenCLIP scoring for the 2026-11-29 rule ablation.

Renderer: `tools/render4.py`, the frozen V3 renderer (2x2 grid of four fixed views, 1024 px).
CLIP:     OpenCLIP ViT-B-32 `laion2b_s34b_b79k`, the same frozen weights and the same recipe as
          `results/v3/pipeline.py` (21 category prompts, 3 templates each, 4 view crops, mean
          cosine).  No calibration is applied: the M1 label-margin threshold was fitted on the
          judge slice under the old distribution, and the research decision of 2026-11-29 says
          that calibration must not be assumed to transfer.  Reported quantity is raw top-1
          correctness (top1 == the prompt's category), labelled exploratory.

  python results/v3/physics_rule_ablation/render_clip.py --cmd render --workers 8
  python results/v3/physics_rule_ablation/render_clip.py --cmd clip
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# ABL_HOME / ABL_RUNS let the render+CLIP stage be exercised on a fixture in a temp dir.
import os
HOME = Path(os.environ["ABL_HOME"]) if os.environ.get("ABL_HOME") else HERE
RUNS = Path(os.environ["ABL_RUNS"]) if os.environ.get("ABL_RUNS") else HERE / "runs"
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

CATS = ["basket", "bed", "bench", "birdhouse", "bookshelf", "bottle", "bowl", "bus", "camera", "car", "chair",
        "guitar", "jar", "mug", "piano", "pot", "sofa", "table", "tower", "train", "vessel"]
CAT2ID = {c: i for i, c in enumerate(CATS)}


def items():
    out = []
    for f in sorted((RUNS).glob("eval_ruleab_*.jsonl")):
        stem = f.stem
        for ln in f.read_text(encoding="utf8").splitlines():
            if not ln.strip():
                continue
            r = json.loads(ln)
            raw = r["attempts"][0]["raw"] if "attempts" in r else r.get("raw", "")
            out.append((f"{stem}|{r['structure_id']}", raw, r.get("caption", "")))
    return out


def _render_one(args):
    key, raw = args
    from render4 import render4
    return key, render4(raw or "", HOME / "img" / (key.replace("|", "__") + ".png"))


def cmd_render(workers):
    from multiprocessing import Pool
    (HOME / "img").mkdir(exist_ok=True)
    p = HOME / "render_ablation.json"
    R = json.loads(p.read_text()) if p.exists() else {}
    todo = [(k, r) for k, r, _ in items() if k not in R]
    print(len(todo), "to render", flush=True)
    with Pool(workers) as pool:
        for n, (k, st) in enumerate(pool.imap_unordered(_render_one, todo, chunksize=2)):
            R[k] = st
            if n % 50 == 0:
                p.write_text(json.dumps(R))
                print(n, flush=True)
    p.write_text(json.dumps(R))
    print("done", len(R))


def cmd_clip():
    import torch
    import open_clip
    from PIL import Image
    model, _, pre = open_clip.create_model_and_transforms("ViT-B-32", pretrained="laion2b_s34b_b79k")
    model.eval()
    tok = open_clip.get_tokenizer("ViT-B-32")
    T = ["a LEGO model of a {}", "a small brick-built {}", "a toy construction of a {}"]
    with torch.no_grad():
        te = []
        for c in CATS:
            e = model.encode_text(tok([t.format(c) for t in T]))
            e = e / e.norm(dim=-1, keepdim=True)
            e = e.mean(0)
            te.append(e / e.norm())
        te = torch.stack(te)
    p = HOME / "clip_ablation.json"
    C = json.loads(p.read_text()) if p.exists() else {}
    Rn = json.loads((HOME / "render_ablation.json").read_text())
    todo = [k for k, _, _ in items() if k not in C and Rn.get(k, {}).get("renderable")]
    print(len(todo), "to score", flush=True)
    for n, k in enumerate(todo):
        im = Image.open(HOME / "img" / (k.replace("|", "__") + ".png")).convert("RGB")
        W, H = im.size
        views = [im.crop((x, y, x + W // 2, y + H // 2)) for y in (0, H // 2) for x in (0, W // 2)]
        with torch.no_grad():
            ie = model.encode_image(torch.stack([pre(v) for v in views]))
            ie = ie / ie.norm(dim=-1, keepdim=True)
            s = (ie @ te.T).mean(0)
        top = s.argsort(descending=True)[:2].tolist()
        C[k] = {"top1": CATS[top[0]], "top2": CATS[top[1]], "score1": float(s[top[0]]),
                "margin": float(s[top[0]] - s[top[1]]), "scores": [round(float(v), 5) for v in s]}
        if n % 50 == 0:
            p.write_text(json.dumps(C))
            print(n, flush=True)
    p.write_text(json.dumps(C))
    print("done", len(C))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--cmd", required=True, choices=["render", "clip"])
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    cmd_render(a.workers) if a.cmd == "render" else cmd_clip()
