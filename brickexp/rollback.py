"""P3: collision-aware prefix rollback at a fixed checkpoint (k=0 prompt, no feedback text).
Round 0 = plain generation. After each round, outputs that fail the connectivity checker are truncated to the
bricks before first_bad_index and the model continues from that prefix (assistant-turn continuation);
failures without a brick index (global disconnection) restart from scratch. Up to --rounds resamples.
  python -m brickexp.rollback --model merged --tag E1_ep5_rb10 --out_dir runs --rounds 10
Output rows keep the eval format (attempts[0] = final structure) plus per-round history.
"""
from __future__ import annotations

import argparse, json, time
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True); ap.add_argument("--tag", required=True)
    ap.add_argument("--out_dir", default="runs"); ap.add_argument("--rounds", type=int, default=10)
    ap.add_argument("--temperature", type=float, default=0.6); ap.add_argument("--max_tokens", type=int, default=3072)
    ap.add_argument("--eval_jsonl", default=None)
    a = ap.parse_args()
    from vllm import LLM, SamplingParams
    from .checker import check
    from .data import get_eval_set
    from .prompts import initial_messages
    recs = [json.loads(l) for l in open(a.eval_jsonl, encoding="utf-8")] if a.eval_jsonl else get_eval_set(30)
    llm = LLM(model=a.model, dtype="half", max_model_len=16384, gpu_memory_utilization=0.85, seed=0)
    tok = llm.get_tokenizer()
    sp = SamplingParams(temperature=a.temperature, top_p=0.95, max_tokens=a.max_tokens)
    heads = [tok.apply_chat_template(initial_messages(r["caption"]), tokenize=False, add_generation_prompt=True)
             for r in recs]
    st = [{"structure_id": r["structure_id"], "bucket": r["bucket"], "caption": r["caption"], "prefix": "",
           "final": None, "ok": False, "history": [], "solved_round": None} for r in recs]
    t0 = time.time()
    for rnd in range(a.rounds + 1):
        act = [i for i, s in enumerate(st) if not s["ok"]]
        if not act: break
        outs = llm.generate([heads[i] + st[i]["prefix"] for i in act], sp, use_tqdm=False)
        for i, o in zip(act, outs):
            s = st[i]; full = s["prefix"] + o.outputs[0].text
            lines = [l for l in full.split("\n") if l.strip()]
            text = "\n".join(lines); r = check(text, use_gurobi=False)
            s["final"] = text; s["ok"] = bool(r.ok)
            s["history"].append({"round": rnd, "prefix_bricks": s["prefix"].count("\n"), "n_bricks": len(lines),
                                 "ok": s["ok"], "failure": r.failure, "first_bad_index": r.first_bad_index})
            if s["ok"]: s["solved_round"] = rnd; continue
            fb = r.first_bad_index
            s["prefix"] = ("\n".join(lines[:fb]) + "\n") if fb else ""
        print(f"round {rnd}: solved {sum(s['ok'] for s in st)}/{len(st)}  {time.time() - t0:.0f}s", flush=True)
    od = Path(a.out_dir); od.mkdir(parents=True, exist_ok=True)
    with open(od / f"eval_{a.tag}.jsonl", "w", encoding="utf-8") as f:
        for s in st:
            row = {k: v for k, v in s.items() if k != "prefix"}
            row["attempts"] = [{"attempt": 0, "raw": s["final"], "ok": s["ok"]}]
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    curve = {k: sum(s["solved_round"] is not None and s["solved_round"] <= k for s in st) for k in range(a.rounds + 1)}
    (od / f"summary_{a.tag}.json").write_text(json.dumps({"tag": a.tag, "n": len(st), "curve": curve,
                                                         "seconds": time.time() - t0}, indent=1))
    print(json.dumps(curve))


if __name__ == "__main__":
    main()
