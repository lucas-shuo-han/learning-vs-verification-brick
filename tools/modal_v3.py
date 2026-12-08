"""V3 (ai_review9 Lean Route III v2) jobs on Modal A10G.
  modal run tools/modal_v3.py::valloss
  modal run --detach tools/modal_v3.py::budget --ckpt snap_1185 --budgets "0 1 10 50" --seeds "0 1 2" --ev eval90 --tag m1
"""
from pathlib import Path
import modal, subprocess
ROOT = Path(__file__).resolve().parent.parent
BASE = "Qwen/Qwen2.5-1.5B-Instruct"
image = (modal.Image.debian_slim(python_version="3.11").pip_install("vllm")
         .pip_install("peft", "datasets", "networkx").run_commands("pip uninstall -y -q torchao || true")
         .add_local_dir(ROOT / "brickexp", "/repo/brickexp", ignore=["**/__pycache__"])
         .add_local_dir(ROOT / "vendor/BrickGPT/src/brickgpt", "/repo/vendor/BrickGPT/src/brickgpt", ignore=["**/__pycache__"])
         .add_local_dir(ROOT / "data/splits", "/repo/data/splits")
         .add_local_file(ROOT / "data/mix/heldout_clean.jsonl", "/repo/data/mix/heldout_clean.jsonl")
         .add_local_dir(ROOT / "results/long_A/final/snap_237", "/snaps/snap_237")
         .add_local_dir(ROOT / "results/long_A/final/snap_474", "/snaps/snap_474")
         .add_local_dir(ROOT / "results/long_A/final/snap_1185", "/snaps/snap_1185"))
vol = modal.Volume.from_name("rlthelego-e3"); hf = modal.Volume.from_name("rlthelego-hf-cache")
app = modal.App("rlthelego-v3", image=image)

def _env():
    import os; os.environ["HF_HOME"] = "/hf"; os.chdir("/repo"); os.makedirs("/out/v3", exist_ok=True)

@app.function(gpu="A10G", volumes={"/out": vol, "/hf": hf}, timeout=3 * 3600)
def valloss_remote() -> str:
    _env()
    p = subprocess.run(["python", "-m", "brickexp.val_loss", "--model", BASE, "--data", "data/mix/heldout_clean.jsonl",
                        "--adapters", "ep1=/snaps/snap_237", "ep2=/snaps/snap_474", "ep5=/snaps/snap_1185",
                        "--max_len", "3072", "--out", "/out/v3/val_loss_E1.json"], capture_output=True, text=True)
    vol.commit(); return p.stdout[-3000:] + p.stderr[-2000:]

@app.function(gpu="A10G", volumes={"/out": vol, "/hf": hf}, timeout=8 * 3600)
def budget_remote(ckpt: str, budgets: str, seeds: str, ev: str, tag: str, limit: int) -> str:
    _env(); m = f"/tmp/merged_{ckpt}"
    subprocess.run(["python", "-c", f"import torch;from peft import PeftModel;from transformers import AutoModelForCausalLM as M,AutoTokenizer as T;"
                    f"b=M.from_pretrained('{BASE}',dtype=torch.float16,device_map={{'':0}});PeftModel.from_pretrained(b,'/snaps/{ckpt}').merge_and_unload().save_pretrained('{m}');"
                    f"T.from_pretrained('{BASE}').save_pretrained('{m}')"], check=True)
    res = []
    for sd in seeds.split():
        for B in budgets.split():
            t = f"{tag}_{ckpt}_B{B}_s{sd}"
            with open(f"/out/v3/{t}.log", "w") as log:
                p = subprocess.run(["python", "-m", "brickexp.brick_reject", "--model", m, "--arm", "budget", "--budget", B,
                                    "--eval_jsonl", f"data/splits/{ev}.jsonl", "--out_dir", "/out/v3", "--tag", t,
                                    "--limit", str(limit), "--seed", sd], stdout=log, stderr=subprocess.STDOUT)
            vol.commit(); res.append(f"B{B}/s{sd}:{p.returncode}")
    return " ".join(res)

@app.local_entrypoint()
def valloss():
    print(valloss_remote.remote())

@app.local_entrypoint()
def budget(ckpt: str = "snap_1185", budgets: str = "0 1 10 50", seeds: str = "0", ev: str = "p4_val30", tag: str = "smoke", limit: int = 0):
    print(budget_remote.remote(ckpt, budgets, seeds, ev, tag, limit))
