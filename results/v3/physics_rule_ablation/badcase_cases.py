"""Bad-case assembly for the R2 ablation (offline; reads the frozen 540 outputs only).

Three classes, paired by (prompt, checkpoint, seed) across B50_sup (R1+R2) and
B50_nosup (R1 only):

  C1  R2 on valid, R2 off invalid          38 pairs -> 5 shown
  C2  R2 on invalid, R2 off valid           4 pairs -> 4 shown (all of them)
  C3  physically valid, semantically wrong 73 outputs -> 5 shown

Selection rule (fixed before looking at the images, so it is not cherry-picking by looks):
  C1  require a clean fork (same candidate at the fork step, only the verdict differs);
      then take one case per failure mechanism, longest shared prefix first, covering both
      checkpoints and both failure mechanisms (unsupported brick accepted / rejection budget
      exhausted into the unchecked free-generation fallback).
  C2  all four exist; show all four.
  C3  cover the observed confusion range: rank of the true label under CLIP = 21 / 11 / 3 / 2,
      both checkpoints, and one output from the no-validator arm (B0) so that the effect is not
      presented as an R2 artifact.

Writes badcase_cases.json and img_pairs/*.png (side-by-side composites).
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
DEV = HERE.parents[2] / "data/splits/p4_val30.jsonl"
CATS = ["basket", "bed", "bench", "birdhouse", "bookshelf", "bottle", "bowl", "bus", "camera", "car",
        "chair", "guitar", "jar", "mug", "piano", "pot", "sofa", "table", "tower", "train", "vessel"]

PICKS_C1 = [("ep1", 2, "277f829c-cf44-4cc0-b801-b3b75b5e0e7b", "S=1 的完整成功 / 砖数不膨胀"),
            ("ep1", 1, "5522effc-a64c-415b-983f-e526b58af3d1", "共享前缀最长 / 预算耗尽后自由补全"),
            ("ep1", 1, "27710842-bd30-42db-a640-2e5466f9aa22", "砖数爆炸 / 悬空砖最多"),
            ("ep1", 0, "db947f4b-87ae-4ad3-819f-ebe94a14b78a", "无悬空砖但整体不连通（悬挂链）"),
            ("ep5", 0, "1f43dca5-ef49-4039-9f32-6beef2f2a4ac", "ep5 上的同类对照")]
PICKS_C3 = [("ep1", "B50_sup", 2, "ab136a13-2b6a-4c88-94f2-fbfe4395d185", "真实类别被 CLIP 排到第 21（最后一名）"),
            ("ep1", "B0", 1, "c207f87d-f81b-432e-9bbc-1eeda7addfae", "无验证器的臂同样错，不是 R2 造成"),
            ("ep5", "B50_sup", 1, "8c74910b-f16f-49c8-b28d-785b50c82de4", "真实类别排第 2，差距 0.042"),
            ("ep1", "B50_sup", 2, "27710842-bd30-42db-a640-2e5466f9aa22", "非 tower 混淆：piano 读成 table"),
            ("ep1", "B50_sup", 0, "43b1d82a-0c0a-4739-b5a4-31568dff8f82", "空心体被读成实心塔，真实类别排第 3")]


def font(sz):
    for n in ("arial.ttf", "segoeui.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(n, sz)
        except OSError:
            continue
    return ImageFont.load_default()


def composite(out: Path, panels, w=620):
    """panels = [(png, title, subtitle), ...] -> one labelled side-by-side strip."""
    ims = []
    for p, t, s in panels:
        im = Image.open(p).convert("RGB")
        im = im.resize((w, w), Image.LANCZOS)
        ims.append((im, t, s))
    hh = 52
    cv = Image.new("RGB", (w * len(ims) + 12 * (len(ims) - 1), w + hh), "white")
    d = ImageDraw.Draw(cv)
    f1, f2 = font(21), font(17)
    x = 0
    for im, t, s in ims:
        d.text((x + 6, 5), t, fill=(0, 0, 0), font=f1)
        d.text((x + 6, 29), s, fill=(90, 90, 90), font=f2)
        cv.paste(im, (x, hh))
        x += w + 12
    out.parent.mkdir(exist_ok=True)
    cv.save(out, optimize=True)
    return out


def main():
    pairs = json.load(open(HERE / "badcase_pairs.json", encoding="utf-8"))
    clip = json.load(open(HERE / "clip_ablation.json", encoding="utf-8"))
    dev = {json.loads(l)["structure_id"]: json.loads(l)
           for l in DEV.read_text(encoding="utf-8").splitlines() if l.strip()}
    rows = {(r["ckpt"], r["cond"], int(r["seed"]), r["prompt"]): r for r in
            csv.DictReader(open(HERE / "per_sample.tsv", encoding="utf-8"), delimiter="\t")}
    P = {(r["ckpt"], r["seed"], r["prompt"]): r for r in pairs["pairs"]}

    def ran(k, lab):
        s = clip[k]["scores"]
        order = sorted(range(21), key=lambda j: -s[j])
        return order.index(CATS.index(lab)) + 1, s[CATS.index(lab)], order

    out = {"c1": [], "c2": [], "c3": []}

    # ---------------- C1 ------------------------------------------------
    for n, (ck, sd, pr, why) in enumerate(PICKS_C1, 1):
        r = P[(ck, sd, pr)]
        a = rows[(ck, "B50_sup", sd, pr)]
        b = rows[(ck, "B50_nosup", sd, pr)]
        cid = f"C1-{n}"
        comp = composite(HERE / "img_pairs" / f"{cid}.png",
                         [(HERE / "img" / f"{r['sup']['tag']}__{pr}.png", "R2 ON  (R1+R2)",
                           f"V={r['sup']['V']}  S={r['sup']['S']}  {r['sup']['n_bricks']} bricks  "
                           f"gurobi={r['sup']['gurobi']}"),
                          (HERE / "img" / f"{r['nosup']['tag']}__{pr}.png", "R2 OFF (R1 only)",
                           f"V={r['nosup']['V']}  S={r['nosup']['S']}  {r['nosup']['n_bricks']} bricks  "
                           f"gurobi={r['nosup']['gurobi']}")])
        out["c1"].append({
            "id": cid, "why": why, "ckpt": ck, "seed": sd, "prompt": pr, "label": r["label"],
            "caption": dev[pr]["caption"], "ref_bricks": dev[pr]["n_bricks"], "bucket": dev[pr]["bucket"],
            "image": str(comp.relative_to(HERE)).replace("\\", "/"),
            "sup": dict(r["sup"], fb=a["fallback"], free=int(a["n_free_lines"]),
                        fallback_step=a["fallback_step"], top1=clip[a["key"]]["top1"],
                        top2=clip[a["key"]]["top2"]),
            "nosup": dict(r["nosup"], fb=b["fallback"], free=int(b["n_free_lines"]),
                          fallback_step=b["fallback_step"], top1=clip[b["key"]]["top1"],
                          top2=clip[b["key"]]["top2"]),
            "fork": r["fork"], "fm_sup": r["fm_sup"], "fm_nosup": r["fm_nosup"],
            "rej_sup": r["rej_reasons_sup"], "rej_nosup": r["rej_reasons_nosup"],
        })

    # ---------------- C2 ------------------------------------------------
    for n, r in enumerate(pairs["classes"]["c2_sup_fail_nosup_ok"], 1):
        ck, sd, pr = r["ckpt"], r["seed"], r["prompt"]
        a = rows[(ck, "B50_sup", sd, pr)]
        b = rows[(ck, "B50_nosup", sd, pr)]
        cid = f"C2-{n}"
        comp = composite(HERE / "img_pairs" / f"{cid}.png",
                         [(HERE / "img" / f"{r['sup']['tag']}__{pr}.png", "R2 ON  (R1+R2)",
                           f"V={r['sup']['V']}  S={r['sup']['S']}  {r['sup']['n_bricks']} bricks  "
                           f"gurobi={r['sup']['gurobi']}"),
                          (HERE / "img" / f"{r['nosup']['tag']}__{pr}.png", "R2 OFF (R1 only)",
                           f"V={r['nosup']['V']}  S={r['nosup']['S']}  {r['nosup']['n_bricks']} bricks  "
                           f"gurobi={r['nosup']['gurobi']}")])
        out["c2"].append({
            "id": cid, "ckpt": ck, "seed": sd, "prompt": pr, "label": r["label"],
            "caption": dev[pr]["caption"], "ref_bricks": dev[pr]["n_bricks"], "bucket": dev[pr]["bucket"],
            "image": str(comp.relative_to(HERE)).replace("\\", "/"),
            "sup": dict(r["sup"], fb=a["fallback"], free=int(a["n_free_lines"]),
                        fallback_step=a["fallback_step"], top1=clip[a["key"]]["top1"],
                        top2=clip[a["key"]]["top2"]),
            "nosup": dict(r["nosup"], fb=b["fallback"], free=int(b["n_free_lines"]),
                          fallback_step=b["fallback_step"], top1=clip[b["key"]]["top1"],
                          top2=clip[b["key"]]["top2"]),
            "fork": r["fork"], "fm_sup": r["fm_sup"], "fm_nosup": r["fm_nosup"],
            "rej_sup": r["rej_reasons_sup"], "rej_nosup": r["rej_reasons_nosup"],
        })

    # ---------------- C3 ------------------------------------------------
    for n, (ck, cond, sd, pr, why) in enumerate(PICKS_C3, 1):
        hit = [v for k, v in rows.items() if k[0] == ck and k[1] == cond and k[2] == sd
               and k[3] == pr]
        assert len(hit) == 1, (ck, cond, sd, pr, len(hit))
        v = hit[0]
        lab, key = v["label"], v["key"]
        assert int(v["V"]) == 1 and int(v["S"]) == 0
        rk, sc, order = ran(key, lab)
        cid = f"C3-{n}"
        comp = composite(HERE / "img_pairs" / f"{cid}.png",
                         [(HERE / "img" / (key.replace("|", "__") + ".png"),
                           f"{lab.upper()}  (physically valid)",
                           f"{v['n_bricks']} bricks  gurobi={v['gurobi']}  CLIP->{clip[key]['top1'].upper()} "
                           f"({clip[key]['margin']:+.3f})  true-label rank {rk}/21")],
                         w=760)
        out["c3"].append({
            "id": cid, "why": why, "ckpt": ck, "cond": cond, "seed": sd, "key": key, "prompt": pr,
            "label": lab, "caption": dev[pr]["caption"], "ref_bricks": dev[pr]["n_bricks"],
            "bucket": dev[pr]["bucket"], "n_bricks": int(v["n_bricks"]), "gurobi": v["gurobi"],
            "rej": int(v["rejections"]), "fb": v["fallback"],
            "top1": clip[key]["top1"], "top2": clip[key]["top2"], "margin": clip[key]["margin"],
            "label_rank": rk, "label_score": sc, "top1_score": clip[key]["scores"][order[0]],
            "top5": [(CATS[j], round(clip[key]["scores"][j], 4)) for j in order[:5]],
            "image": str(comp.relative_to(HERE)).replace("\\", "/"),
        })

    (HERE / "badcase_cases.json").write_text(json.dumps(out, ensure_ascii=False, indent=1),
                                            encoding="utf-8")
    for grp in ("c1", "c2", "c3"):
        print(f"--- {grp} ---")
        for c in out[grp]:
            if grp == "c3":
                print(f"{c['id']} {c['ckpt']} {c['cond']} s{c['seed']} {c['label']:9s}->{c['top1']:10s} "
                      f"rank {c['label_rank']:2d} m={c['margin']:+.3f} n={c['n_bricks']:3d} {c['image']}")
            else:
                print(f"{c['id']} {c['ckpt']} s{c['seed']} {c['label']:9s} k={c['fork']['k']:3d} "
                      f"sup V{c['sup']['V']}S{c['sup']['S']} {c['sup']['n_bricks']:4d}b fb={c['sup']['fb']}/"
                      f"{c['sup']['free']:<4d} | nosup V{c['nosup']['V']}S{c['nosup']['S']} "
                      f"{c['nosup']['n_bricks']:4d}b fb={c['nosup']['fb']}/{c['nosup']['free']:<4d} "
                      f"{c['image']}")


if __name__ == "__main__":
    main()
