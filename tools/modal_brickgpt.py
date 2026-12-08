"""M3 (ai_review9): official BrickGPT weights (AvaLovelace/BrickGPT) on the 30 dev prompts, two conditions:
  raw  : max_brick_rejections=0, max_regenerations=0   (no inference-time correction)
  full : official defaults (rejection sampling + rollback/regeneration), except use_gurobi=False on Modal
         (no Gurobi licence in the container; BrickGPT then falls back to its connectivity stability check).
Final physics is re-checked locally with our Gurobi like every other condition.
  modal run tools/modal_brickgpt.py --limit 5 --tag smoke
"""
from pathlib import Path
import modal
ROOT = Path(__file__).resolve().parent.parent
image = (modal.Image.debian_slim(python_version="3.11")
         .pip_install("torch==2.7.0", "transformers==4.51.3", "peft==0.15.2", "numpy<2", "gurobipy", "accelerate")
         .add_local_dir(ROOT / "vendor/BrickGPT/src/brickgpt", "/repo/brickgpt", ignore=["**/__pycache__", "render_bricks.py"])
         .add_local_file(ROOT / "data/splits/p4_val30.jsonl", "/repo/p4_val30.jsonl"))
vol = modal.Volume.from_name("rlthelego-e3"); hf = modal.Volume.from_name("rlthelego-hf-cache")
app = modal.App("rlthelego-brickgpt", image=image)


@app.function(gpu="A10G", volumes={"/out": vol, "/hf": hf}, timeout=4 * 3600)
def run(limit: int, tag: str, conds: str) -> str:
    import json, os, sys, time, random
    os.environ["HF_HOME"] = "/hf"; sys.path.insert(0, "/repo"); os.makedirs("/out/v3", exist_ok=True)
    import torch, transformers
    from brickgpt.models.brickgpt import BrickGPT, BrickGPTConfig
    recs = [json.loads(l) for l in open("/repo/p4_val30.jsonl", encoding="utf-8") if l.strip()]
    if limit: recs = recs[:limit]
    # BrickGPT = LoRA on gated meta-llama/Llama-3.2-1B-Instruct. Use the public redistribution (unsloth mirror, same weights,
    # Llama 3.2 Community License permits redistribution), merge the official adapter, point BrickGPT at the merged dir.
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer
    MERGED = "/tmp/brickgpt_merged"
    if not os.path.exists(MERGED):
        base = AutoModelForCausalLM.from_pretrained("unsloth/Llama-3.2-1B-Instruct", torch_dtype=torch.float32)
        PeftModel.from_pretrained(base, "AvaLovelace/BrickGPT").merge_and_unload().save_pretrained(MERGED)
        AutoTokenizer.from_pretrained("AvaLovelace/BrickGPT").save_pretrained(MERGED)
    msg = []
    for cond in conds.split():
        kw = dict(use_gurobi=False, device="cuda", model_name_or_path=MERGED)
        if cond == "raw": kw.update(max_brick_rejections=0, max_regenerations=0)
        model = BrickGPT(BrickGPTConfig(**kw)); rows = []; t0 = time.time()
        for i, r in enumerate(recs):
            random.seed(i); torch.manual_seed(i); transformers.set_seed(i)
            t = time.time(); out = model(r["caption"])
            rows.append({"structure_id": r["structure_id"], "caption": r["caption"], "cond": cond, "raw": out["bricks"].to_txt(),
                         "n_bricks": len(out["bricks"]), "rejection_reasons": dict(out["rejection_reasons"]),
                         "n_regenerations": out["n_regenerations"], "seconds": time.time() - t})
            print(cond, i, len(out["bricks"]), f"{time.time() - t:.0f}s", flush=True)
        with open(f"/out/v3/brickgpt_{tag}_{cond}.jsonl", "w") as f:
            for x in rows: f.write(json.dumps(x) + "\n")
        vol.commit(); msg.append(f"{cond}: {len(rows)} in {time.time() - t0:.0f}s")
    return " | ".join(msg)


@app.local_entrypoint()
def main(limit: int = 5, tag: str = "smoke", conds: str = "raw full"):
    print(run.remote(limit, tag, conds))
