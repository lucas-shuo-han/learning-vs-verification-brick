"""EXP-WO-001 step 2 (GPU): fixed-prefix proposal audit for one checkpoint.

Two stages, run as separate processes so HF and vLLM never share GPU memory:
  --stage nll     teacher-forced NLL of the gold next-brick line (target = gold + "\\n") given the frozen prefix
  --stage sample  K next-brick proposals per prefix, verifier OFF, prefix never changes

Prompt construction is byte-identical to brickexp/brick_reject.py:
  chat_template(initial_messages(caption), add_generation_prompt=True) + "".join(b + "\\n" for b in prefix)
Sampling is identical to brick_reject per-brick calls: T=0.6, top_p=1, top_k=-1, max_tokens=24, stop=["\\n"].
Seed of draw k at prefix p: seed_of("wo001", prefix_id, k) -- identical across checkpoints (common seeds).

  python audit_gpu.py --stage nll    --model MERGED_DIR --ckpt 237 --manifest prefixes_main.jsonl --out OUT
  python audit_gpu.py --stage sample --model MERGED_DIR --ckpt 237 --manifest prefixes_main.jsonl --out OUT
CPU smoke (no vLLM): --backend hf --base Qwen/Qwen2.5-1.5B-Instruct --adapter SNAP_DIR (model = base+LoRA via peft)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

SAMPLING = {"temperature": 0.6, "top_p": 1.0, "top_k": -1, "max_tokens": 24, "stop": ["\n"]}


def seed_of(*k) -> int:  # same function as brickexp.brick_reject.seed_of
    return int(hashlib.sha256("/".join(map(str, k)).encode()).hexdigest()[:8], 16)


def load_manifest(p, limit=0):
    rows = [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]
    return rows[:limit] if limit else rows


def build_prompt(tok, row):
    from brickexp.prompts import initial_messages
    head = tok.apply_chat_template(initial_messages(row["caption"]), tokenize=False, add_generation_prompt=True)
    return head + "".join(b + "\n" for b in row["prefix"])


def load_hf(a):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    dev = "cuda" if torch.cuda.is_available() and not a.cpu else "cpu"
    dt = torch.float16 if dev == "cuda" else torch.float32
    src = a.base if a.adapter else a.model
    try:
        m = AutoModelForCausalLM.from_pretrained(src, dtype=dt)
    except TypeError:
        m = AutoModelForCausalLM.from_pretrained(src, torch_dtype=dt)
    if a.adapter:
        from peft import PeftModel
        m = PeftModel.from_pretrained(m, a.adapter)
    m.to(dev).eval()
    tok = AutoTokenizer.from_pretrained(a.base if a.adapter else a.model)
    return m, tok, dev


def stage_nll(a, rows, out):
    import torch
    m, tok, dev = load_hf(a)
    f = open(out, "w", encoding="utf-8")
    t0 = time.time()
    for i, r in enumerate(rows):
        prompt = build_prompt(tok, r)
        tgt = r["target"] + "\n"
        p_ids = tok(prompt, add_special_tokens=False)["input_ids"]
        t_ids = tok(tgt, add_special_tokens=False)["input_ids"]
        joint = tok(prompt + tgt, add_special_tokens=False)["input_ids"]
        ids = torch.tensor([p_ids + t_ids], device=dev)
        keep = len(t_ids) + 1
        with torch.no_grad():
            try:
                lg = m(input_ids=ids, logits_to_keep=keep).logits[0]
            except TypeError:
                lg = m(input_ids=ids).logits[0]
            lg = lg[-keep:-1].float()  # positions predicting each target token
            lp = torch.log_softmax(lg, -1)
            y = torch.tensor(t_ids, device=dev)
            tlp = lp.gather(1, y[:, None])[:, 0]
            greedy = lp.argmax(-1)
        tl = [round(float(x), 6) for x in tlp]
        rec = {"prefix_id": r["prefix_id"], "ckpt": a.ckpt, "type": r["type"], "structure_id": r["structure_id"],
               "n_prompt_tokens": len(p_ids), "n_target_tokens": len(t_ids),
               "target_tokens": tok.convert_ids_to_tokens(t_ids), "token_logprobs": tl,
               "nll_brick": -sum(tl), "nll_token": -sum(tl) / len(tl),
               "nll_brick_no_newline": -sum(tl[:-1]) if len(tl) > 1 else None,
               "greedy_matches_all": bool((greedy == y).all()),
               "joint_tokenization_agrees": joint == p_ids + t_ids}
        f.write(json.dumps(rec) + "\n")
        if i % 50 == 0:
            print(f"nll {a.ckpt} {i}/{len(rows)} {time.time() - t0:.0f}s", flush=True)
    f.close()
    return time.time() - t0


def stage_sample_vllm(a, rows, out):
    from vllm import LLM, SamplingParams
    llm = LLM(model=a.model, dtype="half", max_model_len=16384, gpu_memory_utilization=0.85, seed=0,
              enable_prefix_caching=True)
    tok = llm.get_tokenizer()
    t0 = time.time()
    f = open(out, "w", encoding="utf-8")
    CH = 64  # prefixes per generate call (x K requests)
    for s in range(0, len(rows), CH):
        chunk = rows[s:s + CH]
        prompts, ps = [], []
        for r in chunk:
            pr = build_prompt(tok, r)
            for k in range(a.K):
                prompts.append(pr)
                ps.append(SamplingParams(seed=seed_of("wo001", r["prefix_id"], k), **SAMPLING))
        outs = llm.generate(prompts, ps, use_tqdm=False)
        for j, r in enumerate(chunk):
            props = []
            for k in range(a.K):
                c = outs[j * a.K + k].outputs[0]
                props.append({"k": k, "seed": seed_of("wo001", r["prefix_id"], k), "text": c.text,
                              "n_tokens": len(c.token_ids), "finish": c.finish_reason,
                              "stop_reason": c.stop_reason if c.stop_reason is None else str(c.stop_reason)})
            f.write(json.dumps({"prefix_id": r["prefix_id"], "ckpt": a.ckpt, "type": r["type"],
                                "structure_id": r["structure_id"], "K": a.K, "proposals": props}) + "\n")
        f.flush()
        print(f"sample {a.ckpt} {s + len(chunk)}/{len(rows)} {time.time() - t0:.0f}s", flush=True)
    f.close()
    return time.time() - t0


def stage_sample_hf(a, rows, out):
    """CPU smoke only: approximates vLLM's stop=["\\n"] by truncating at the first newline."""
    import torch
    m, tok, dev = load_hf(a)
    t0 = time.time()
    f = open(out, "w", encoding="utf-8")
    for r in rows:
        ids = tok(build_prompt(tok, r), add_special_tokens=False, return_tensors="pt")["input_ids"].to(dev)
        props = []
        for k in range(a.K):
            sd = seed_of("wo001", r["prefix_id"], k)
            torch.manual_seed(sd)
            with torch.no_grad():
                g = m.generate(input_ids=ids, attention_mask=torch.ones_like(ids), do_sample=True,
                               temperature=SAMPLING["temperature"], top_p=1.0, top_k=0,
                               max_new_tokens=SAMPLING["max_tokens"], pad_token_id=tok.eos_token_id)
            new = g[0, ids.shape[1]:].tolist()
            eos_ids = {tok.eos_token_id, tok.convert_tokens_to_ids("<|im_end|>")}
            text, fin, sr, n = "", "length", None, 0
            for t in new:
                n += 1
                if t in eos_ids:
                    fin = "stop"; break
                piece = tok.decode([t])
                if "\n" in piece:
                    text += piece.split("\n")[0]; fin, sr = "stop", "\n"; break
                text += piece
            props.append({"k": k, "seed": sd, "text": text, "n_tokens": n, "finish": fin, "stop_reason": sr})
        f.write(json.dumps({"prefix_id": r["prefix_id"], "ckpt": a.ckpt, "type": r["type"],
                            "structure_id": r["structure_id"], "K": a.K, "proposals": props}) + "\n")
    f.close()
    return time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["nll", "sample"], required=True)
    ap.add_argument("--model", help="merged model dir (GPU path)")
    ap.add_argument("--base", default="Qwen/Qwen2.5-1.5B-Instruct")
    ap.add_argument("--adapter", help="LoRA dir: load base+adapter via peft instead of --model")
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--K", type=int, default=32)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--backend", choices=["vllm", "hf"], default="vllm")
    ap.add_argument("--cpu", action="store_true")
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parents[2]), help="dir containing brickexp/")
    a = ap.parse_args()
    sys.path.insert(0, a.repo)
    rows = load_manifest(a.manifest, a.limit)
    od = Path(a.out); od.mkdir(parents=True, exist_ok=True)
    out = od / f"{a.stage}_{a.ckpt}.jsonl"
    if a.stage == "nll":
        dt = stage_nll(a, rows, out)
    elif a.backend == "vllm":
        dt = stage_sample_vllm(a, rows, out)
    else:
        dt = stage_sample_hf(a, rows, out)
    meta = {"stage": a.stage, "ckpt": a.ckpt, "n_prefixes": len(rows), "K": a.K, "backend": a.backend,
            "sampling": SAMPLING, "seconds": round(dt, 1), "manifest": a.manifest,
            "manifest_sha256": hashlib.sha256(Path(a.manifest).read_bytes()).hexdigest(),
            "model": a.model, "adapter": a.adapter}
    (od / f"meta_{a.stage}_{a.ckpt}.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps(meta), flush=True)


if __name__ == "__main__":
    main()
