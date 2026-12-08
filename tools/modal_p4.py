"""P4 per-brick rejection vs whole generation on E1 ep5 (snap_1185), 30 held-out test prompts.
  modal run --detach tools/modal_p4.py --arms "r8 r8s" --limit 5 --tag smoke
  modal run --detach tools/modal_p4.py --arms "r8 r8s" --tag val30
  modal volume get rlthelego-e3 p4 results/v2/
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
         .add_local_dir(ROOT / "results/long_A/final/snap_1185", "/snaps/snap_1185"))
vol = modal.Volume.from_name("rlthelego-e3"); hf = modal.Volume.from_name("rlthelego-hf-cache")
app = modal.App("rlthelego-p4", image=image)

@app.function(gpu="A10G", volumes={"/out": vol, "/hf": hf}, timeout=6 * 3600)
def run(arms: str, limit: int, tag: str, seeds: str = "0", ev: str = "p4_val30") -> str:
    import os; os.environ["HF_HOME"] = "/hf"; os.chdir("/repo"); os.makedirs("/out/p4", exist_ok=True)
    m = "/tmp/merged_ep5"
    subprocess.run(["python", "-c", f"import torch;from peft import PeftModel;from transformers import AutoModelForCausalLM as M,AutoTokenizer as T;"
                    f"b=M.from_pretrained('{BASE}',dtype=torch.float16,device_map={{'':0}});PeftModel.from_pretrained(b,'/snaps/snap_1185').merge_and_unload().save_pretrained('{m}');"
                    f"T.from_pretrained('{BASE}').save_pretrained('{m}')"], check=True)
    res = []
    for sd in seeds.split():
      for arm in arms.split():
        with open(f"/out/p4/{tag}_{arm}_s{sd}.log", "w") as log:
            p = subprocess.run(["python", "-m", "brickexp.brick_reject", "--model", m, "--arm", arm, "--eval_jsonl", f"data/splits/{ev}.jsonl",
                                "--out_dir", "/out/p4", "--tag", f"{tag}_ep5_{arm}_s{sd}", "--limit", str(limit), "--seed", sd], stdout=log, stderr=subprocess.STDOUT)
        vol.commit(); res.append(f"{arm}/s{sd}:{p.returncode}")
    return " ".join(res)

@app.local_entrypoint()
def main(arms: str = "r8 r8s", limit: int = 0, tag: str = "val30", seeds: str = "0", ev: str = "p4_val30"):
    print(run.remote(arms, limit, tag, seeds, ev))
