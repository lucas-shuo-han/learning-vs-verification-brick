"""P4: per-brick rejection sampling vs whole-structure generation at a fixed checkpoint (agreed in ai_review2).
Arms: whole (one sample, check at end), r1 (per-brick, 1 try each), r8 (per-brick, up to 8 tries each; tries include the first).
Per brick only LOCAL checks: format (one 'HxW (x,y,z)' per line, allowed dims), in-grid, no voxel overlap.
Floating/connectivity/stability are checked only on the finished structure (connectivity checker; Gurobi offline).
Limits: max 512 bricks, 32768 generated tokens, 2048 candidate checks per prompt; hitting any = failure.
Seeds are deterministic per request: hash(base_seed, prompt idx, step, try). Every candidate is logged.
  python -m brickexp.brick_reject --model M --arm r8 --eval_jsonl data/splits/p4_val30.jsonl --out_dir runs --tag ep5_r8 [--limit 5]
"""
from __future__ import annotations

import argparse, hashlib, json, re, time
from pathlib import Path

LINE = re.compile(r"(\d+)x(\d+) \((\d+),(\d+),(\d+)\)")
DIMS = {(2, 4), (4, 2), (2, 6), (6, 2), (1, 2), (2, 1), (1, 4), (4, 1), (1, 6), (6, 1), (1, 8), (8, 1), (1, 1), (2, 2)}
G = 20


def seed_of(*k) -> int:
    return int(hashlib.sha256("/".join(map(str, k)).encode()).hexdigest()[:8], 16)


def local_check(line: str, occ: set, support: bool = False):
    m = LINE.fullmatch(line.strip())
    if not m:
        return "format", None
    h, w, x, y, z = map(int, m.groups())
    if (h, w) not in DIMS:
        return "dims", None
    if not (x >= 0 and y >= 0 and x + h <= G and y + w <= G and 0 <= z < G):
        return "out_of_bounds", None
    cells = {(i, j, z) for i in range(x, x + h) for j in range(y, y + w)}
    if cells & occ:
        return "collision", None
    if support and z > 0 and not any((i, j, z - 1) in occ for (i, j, _) in cells):
        return "unsupported", None
    return None, cells


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True); ap.add_argument("--arm", choices=["whole", "r1", "r8", "r8s", "r32s", "r32t", "budget"], required=True)
    ap.add_argument("--eval_jsonl", required=True); ap.add_argument("--out_dir", default="runs"); ap.add_argument("--tag", required=True)
    ap.add_argument("--limit", type=int, default=0); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--temperature", type=float, default=0.6)
    ap.add_argument("--budget", type=int, default=0, help="arm=budget: max total rejections per structure (ai_review9 M1)")
    a = ap.parse_args()
    from vllm import LLM, SamplingParams
    from .checker import check
    from .prompts import initial_messages
    recs = [json.loads(l) for l in open(a.eval_jsonl, encoding="utf-8") if l.strip()]
    if a.limit: recs = recs[:a.limit]
    ix = [r.get("idx", i) for i, r in enumerate(recs)]  # stable prompt id for seeds (subset reruns keep seeds)
    llm = LLM(model=a.model, dtype="half", max_model_len=16384, gpu_memory_utilization=0.85, seed=a.seed,
              enable_prefix_caching=True)
    tok = llm.get_tokenizer()
    heads = [tok.apply_chat_template(initial_messages(r["caption"]), tokenize=False, add_generation_prompt=True) for r in recs]
    MAXB, MAXTOK, MAXCHK = 512, 32768, (4096 if a.arm in ("r32s", "r32t", "budget") else 2048)
    R = {"r1": 1, "r8": 8, "r8s": 8, "r32s": 32, "r32t": 32, "budget": 32}.get(a.arm); SUP = a.arm in ("r8s", "r32s", "r32t", "budget")
    temp_of = (lambda k: min(1.2, a.temperature + 0.15 * (k // 4))) if a.arm == "r32t" else (lambda k: a.temperature)
    t0 = time.time()
    st = [{"idx": r.get("idx", i), "structure_id": r["structure_id"], "caption": r["caption"], "bricks": [], "occ": set(), "tokens": 0, "checks": 0,
           "tries": 0, "log": [], "end": None, "rej": 0, "fb": None} for i, r in enumerate(recs)]
    if a.arm == "whole":
        ps = [SamplingParams(temperature=a.temperature, top_p=1.0, top_k=-1, max_tokens=MAXTOK if MAXTOK < 16000 else 12000,
                             seed=seed_of(a.seed, ix[i], "whole")) for i in range(len(recs))]
        outs = llm.generate(heads, ps, use_tqdm=False)
        for s, o in zip(st, outs):
            s["bricks"] = [l for l in o.outputs[0].text.split("\n") if l.strip()]
            s["tokens"] = len(o.outputs[0].token_ids); s["end"] = "eos" if o.outputs[0].finish_reason == "stop" else "length"
    else:
        act = list(range(len(recs)))
        if a.arm == "budget" and a.budget == 0:
            for s in st: s["fb"] = {"step": 0, "reason": "budget_zero"}
            act = []
        while act:
            ps = [SamplingParams(temperature=temp_of(st[i]["tries"]), top_p=1.0, top_k=-1, max_tokens=24, stop=["\n"],
                                 seed=seed_of(a.seed, ix[i], len(st[i]["bricks"]), st[i]["tries"])) for i in act]
            prompts = [heads[i] + "".join(b + "\n" for b in st[i]["bricks"]) for i in act]
            outs = llm.generate(prompts, ps, use_tqdm=False)
            nxt = []
            for i, o in zip(act, outs):
                s = st[i]; c = o.outputs[0]; line = c.text.strip()
                s["tokens"] += len(c.token_ids)
                eos = c.finish_reason == "stop" and c.stop_reason is None  # EOS, not the "\n" stop string
                if not line and eos:
                    s["end"] = "eos"; s["log"].append({"step": len(s["bricks"]), "try": s["tries"], "cand": "", "res": "eos"}); continue
                s["checks"] += 1
                if c.finish_reason == "length":  # 24-token cap hit: never a complete brick
                    err, cells = "truncated", None
                else:
                    err, cells = local_check(line, s["occ"], SUP)
                s["log"].append({"step": len(s["bricks"]), "try": s["tries"], "cand": line, "res": err or "ok", "eos": eos, "finish": c.finish_reason, "T": temp_of(s["tries"]), "seed": seed_of(a.seed, ix[i], len(s["bricks"]), s["tries"])})
                if err is None:
                    s["bricks"].append(line); s["occ"] |= cells; s["tries"] = 0
                    if eos: s["end"] = "eos"; continue
                else:
                    s["tries"] += 1
                    if a.arm == "budget":  # every rejection spends one unit of the global budget
                        s["rej"] += 1
                        if s["rej"] >= a.budget: s["fb"] = {"step": len(s["bricks"]), "reason": "budget_exhausted"}; continue
                        if s["tries"] >= R: s["fb"] = {"step": len(s["bricks"]), "reason": "step_cap"}; continue
                    elif s["tries"] >= R:
                        s["end"] = f"reject_exhausted:{err}"; continue
                if len(s["bricks"]) >= MAXB: s["end"] = "max_bricks"; continue
                if s["tokens"] >= MAXTOK: s["end"] = "max_tokens"; continue
                if s["checks"] >= MAXCHK: s["end"] = "max_checks"; continue
                nxt.append(i)
            act = nxt
            print(f"active {len(act)}  {time.time() - t0:.0f}s", flush=True)
        fb = [i for i in range(len(st)) if st[i]["fb"]]
        if fb:
            ps = [SamplingParams(temperature=a.temperature, top_p=1.0, top_k=-1, max_tokens=max(1, min(12000, MAXTOK - st[i]["tokens"])),
                                 seed=seed_of(a.seed, ix[i], "whole") if st[i]["fb"]["step"] == 0 and st[i]["rej"] == 0
                                 else seed_of(a.seed, ix[i], "fallback", st[i]["fb"]["step"], st[i]["rej"])) for i in fb]
            outs = llm.generate([heads[i] + "".join(b + "\n" for b in st[i]["bricks"]) for i in fb], ps, use_tqdm=False)
            for i, o in zip(fb, outs):
                s = st[i]; c = o.outputs[0]; s["tokens"] += len(c.token_ids)
                free = [l for l in c.text.split("\n") if l.strip()]
                s["fb"]["n_free_lines"] = len(free); s["bricks"] = s["bricks"] + free
                s["end"] = "eos" if c.finish_reason == "stop" else "length"
    od = Path(a.out_dir); od.mkdir(parents=True, exist_ok=True)
    rows = []
    for s in st:
        text = "\n".join(s["bricks"])
        r = check(text, use_gurobi=False) if text else None
        ok = bool(r and r.ok) and s["end"] == "eos"
        rows.append({"idx": s["idx"], "structure_id": s["structure_id"], "caption": s["caption"], "arm": a.arm, "end": s["end"],
                     "n_bricks": len(s["bricks"]), "tokens": s["tokens"], "checks": s["checks"],
                     "final_failure": None if (r and r.ok) else (r.failure if r else "empty"),
                     "budget": a.budget if a.arm == "budget" else None, "rejections_used": s["rej"],
                     "budget_exhausted": bool(s["fb"] and s["fb"]["reason"] == "budget_exhausted"),
                     "fallback_step": s["fb"]["step"] if s["fb"] else None, "fallback_reason": s["fb"]["reason"] if s["fb"] else None,
                     "n_free_lines": s["fb"]["n_free_lines"] if s["fb"] else 0,
                     "attempts": [{"attempt": 0, "raw": text, "ok": ok}], "log": s["log"]})
    with open(od / f"eval_{a.tag}.jsonl", "w", encoding="utf-8") as f:
        for x in rows: f.write(json.dumps(x, ensure_ascii=False) + "\n")
    summ = {"tag": a.tag, "arm": a.arm, "n": len(rows), "ok": sum(x["attempts"][0]["ok"] for x in rows),
            "ends": {}, "gpu_seconds": time.time() - t0, "tokens": sum(x["tokens"] for x in rows)}
    for x in rows: summ["ends"][x["end"]] = summ["ends"].get(x["end"], 0) + 1
    (od / f"summary_{a.tag}.json").write_text(json.dumps(summ, indent=1)); print(json.dumps(summ))


if __name__ == "__main__":
    main()
