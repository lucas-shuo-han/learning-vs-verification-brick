"""V3 post-generation pipeline (frozen protocol ai_review9/gpt_r3.md).
  python results/v3/pipeline.py gurobi   # every output of every M1/M2/BrickGPT file -> gurobi.json (status, runtime), 30 s cap
  python results/v3/pipeline.py render   # every output -> img/<key>.png (render4) + render.json (drop/overlap counts)
  python results/v3/pipeline.py clip     # OpenCLIP ViT-B-32 laion2b_s34b_b79k, 4 views separately -> clip.json
Keys: "<file stem>|<structure_id>". Nothing is removed from any denominator; failures are recorded as statuses.
"""
import json, sys, glob, time
from pathlib import Path
from multiprocessing import Pool, TimeoutError as MPTimeout
O = Path(__file__).parent; R = O.parents[1]; sys.path.insert(0, str(R)); sys.path.insert(0, str(R / "tools"))
CATS = ["basket", "bed", "bench", "birdhouse", "bookshelf", "bottle", "bowl", "bus", "camera", "car", "chair", "guitar",
        "jar", "mug", "piano", "pot", "sofa", "table", "tower", "train", "vessel"]


def outputs():
    for f in sorted(glob.glob(str(O / "eval_m[12]_*.jsonl"))) + sorted(glob.glob(str(O / "brickgpt_dev30_*.jsonl"))):
        stem = Path(f).stem
        for r in map(json.loads, open(f, encoding="utf8")):
            raw = r["attempts"][0]["raw"] if "attempts" in r else r["raw"]
            yield f"{stem}|{r['structure_id']}", raw


def _gurobi(raw):
    from brickexp.checker import check
    t = time.time()
    for _ in range(3):
        x = check(raw or "", use_gurobi=True)
        if x.failure != "checker_error": break
    return {"ok": bool(x.ok), "failure": x.failure, "runtime": time.time() - t}


def _render(args):
    from render4 import render4
    key, raw = args
    return key, render4(raw or "", O / "img" / (key.replace("|", "__") + ".png"))


def main(cmd):
    items = list(outputs())
    if cmd == "gurobi":
        p = O / "gurobi.json"; G = json.load(open(p)) if p.exists() else {}
        todo = [(k, r) for k, r in items if k not in G]; print(len(items), "outputs,", len(todo), "to check", flush=True)
        with Pool(12) as pool:
            jobs = [(k, pool.apply_async(_gurobi, (r,))) for k, r in todo]
            for n, (k, j) in enumerate(jobs):
                try: G[k] = j.get(timeout=30 if n else 120)
                except MPTimeout: G[k] = {"ok": False, "failure": "timeout", "runtime": 30.0}
                if n % 200 == 0: json.dump(G, open(p, "w")); print(n, flush=True)
        json.dump(G, open(p, "w")); print("done", sum(v["ok"] for v in G.values()), "/", len(G))
    if cmd == "render":
        (O / "img").mkdir(exist_ok=True); p = O / "render.json"; Rn = json.load(open(p)) if p.exists() else {}
        todo = [(k, r) for k, r in items if k not in Rn]; print(len(todo), "to render", flush=True)
        with Pool(14) as pool:
            for n, (k, st) in enumerate(pool.imap_unordered(_render, todo, chunksize=4)):
                Rn[k] = st
                if n % 200 == 0: json.dump(Rn, open(p, "w")); print(n, flush=True)
        json.dump(Rn, open(p, "w")); print("done", len(Rn))
    if cmd == "clip":
        import torch, open_clip
        from PIL import Image
        model, _, pre = open_clip.create_model_and_transforms("ViT-B-32", pretrained="laion2b_s34b_b79k"); model.eval()
        tok = open_clip.get_tokenizer("ViT-B-32")
        T = ["a LEGO model of a {}", "a small brick-built {}", "a toy construction of a {}"]
        with torch.no_grad():
            te = []
            for c in CATS:
                e = model.encode_text(tok([t.format(c) for t in T])); e = e / e.norm(dim=-1, keepdim=True)
                e = e.mean(0); te.append(e / e.norm())
            te = torch.stack(te)
        p = O / "clip.json"; C = json.load(open(p)) if p.exists() else {}
        Rn = json.load(open(O / "render.json")); todo = [k for k, _ in items if k not in C and Rn.get(k, {}).get("renderable")]
        print(len(todo), "to score", flush=True)
        for n, k in enumerate(todo):
            im = Image.open(O / "img" / (k.replace("|", "__") + ".png")).convert("RGB"); W, H = im.size
            views = [im.crop((x, y, x + W // 2, y + H // 2)) for y in (0, H // 2) for x in (0, W // 2)]
            with torch.no_grad():
                ie = model.encode_image(torch.stack([pre(v) for v in views])); ie = ie / ie.norm(dim=-1, keepdim=True)
                s = (ie @ te.T).mean(0)
            top = s.argsort(descending=True)[:2].tolist()
            C[k] = {"top1": CATS[top[0]], "top2": CATS[top[1]], "score1": float(s[top[0]]), "margin": float(s[top[0]] - s[top[1]]),
                    "scores": [round(float(v), 5) for v in s]}
            if n % 200 == 0: json.dump(C, open(p, "w")); print(n, flush=True)
        json.dump(C, open(p, "w")); print("done", len(C))


if __name__ == "__main__":
    main(sys.argv[1])
