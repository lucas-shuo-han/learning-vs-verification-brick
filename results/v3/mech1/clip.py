"""Render + frozen OpenCLIP top-1 for every (prompt, arm) final structure of a MECH-1 run file.
Same renderer (tools/render4.py) and CLIP recipe as results/v3/physics_rule_ablation/render_clip.py.
CLIP top-1 is an uncalibrated category proxy, not semantic correctness.
python clip.py RUN.jsonl   ->  RUN_clip.jsonl lines [f"{sid}|{arm}", top1 or null]"""
import json
import os
import sys
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tools"))
CATS = ["basket", "bed", "bench", "birdhouse", "bookshelf", "bottle", "bowl", "bus", "camera", "car", "chair",
        "guitar", "jar", "mug", "piano", "pot", "sofa", "table", "tower", "train", "vessel"]
IMG = HERE / "img"


def rend(a):
    k, txt = a
    from render4 import render4
    p = IMG / (k.replace("|", "__") + ".png")
    if p.exists():
        return k, True
    return k, bool(render4(txt, p).get("renderable"))


def main():
    run = sys.argv[1]
    out = run.replace(".jsonl", "_clip.jsonl")
    done = {json.loads(l)[0] for l in open(out, encoding="utf-8")} if os.path.exists(out) else set()
    todo = []
    for l in open(run, encoding="utf-8"):
        r = json.loads(l)
        for a, v in r["arms"].items():
            k = f'{r["structure_id"]}|{a}'
            if k not in done:
                todo.append((k, v["bricks"]))
    IMG.mkdir(exist_ok=True)
    with Pool(int(os.environ.get("W", "4"))) as p:
        ok = dict(p.imap_unordered(rend, todo, chunksize=4))
    import torch
    import open_clip
    from PIL import Image
    torch.set_num_threads(4)
    m, _, pre = open_clip.create_model_and_transforms("ViT-B-32", pretrained="laion2b_s34b_b79k")
    m.eval()
    tok = open_clip.get_tokenizer("ViT-B-32")
    T = ["a LEGO model of a {}", "a small brick-built {}", "a toy construction of a {}"]
    with torch.no_grad():
        te = []
        for c in CATS:
            e = m.encode_text(tok([t.format(c) for t in T]))
            e = (e / e.norm(dim=-1, keepdim=True)).mean(0)
            te.append(e / e.norm())
        te = torch.stack(te)
    with open(out, "a", encoding="utf-8") as f:
        for k, _ in todo:
            top = None
            if ok.get(k):
                im = Image.open(IMG / (k.replace("|", "__") + ".png")).convert("RGB")
                W, H = im.size
                views = [im.crop((x, y, x + W // 2, y + H // 2)) for y in (0, H // 2) for x in (0, W // 2)]
                with torch.no_grad():
                    ie = m.encode_image(torch.stack([pre(v) for v in views]))
                    s = ((ie / ie.norm(dim=-1, keepdim=True)) @ te.T).mean(0)
                top = CATS[int(s.argmax())]
            f.write(json.dumps([k, top]) + "\n")
    print("done", len(todo))


if __name__ == "__main__":
    main()
