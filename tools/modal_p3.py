"""P3 collision-aware prefix rollback on E1 checkpoints (ep1 = snap_237, ep5 = snap_1185), 90 prompts, 10 rounds.
  modal run --detach tools/modal_p3.py
  modal volume get rlthelego-e3 /p3 results/v2/p3
"""
from pathlib import Path
import modal, subprocess
ROOT = Path(__file__).resolve().parent.parent
BASE = "Qwen/Qwen2.5-1.5B-Instruct"
SNAPS = {"ep1": "snap_237", "ep5": "snap_1185"}
image = (modal.Image.debian_slim(python_version="3.11").pip_install("vllm")
         .pip_install("peft", "datasets", "networkx").run_commands("pip uninstall -y -q torchao || true")
         .add_local_dir(ROOT / "brickexp", "/repo/brickexp", ignore=["**/__pycache__"])
         .add_local_dir(ROOT / "vendor/BrickGPT/src/brickgpt", "/repo/vendor/BrickGPT/src/brickgpt", ignore=["**/__pycache__"])
         .add_local_dir(ROOT / "data/mix", "/repo/data/mix")
         .add_local_dir(ROOT / "results/long_A/final/snap_237", "/snaps/snap_237")
         .add_local_dir(ROOT / "results/long_A/final/snap_1185", "/snaps/snap_1185"))
vol = modal.Volume.from_name("rlthelego-e3"); hf = modal.Volume.from_name("rlthelego-hf-cache")
app = modal.App("rlthelego-p3", image=image)

@app.function(gpu="A10G", volumes={"/out": vol, "/hf": hf}, timeout=4 * 3600)
def run(ep: str) -> str:
    import os; os.environ["HF_HOME"] = "/hf"; os.chdir("/repo")
    m = f"/tmp/merged_{ep}"
    subprocess.run(["python", "-c", f"import torch;from peft import PeftModel;from transformers import AutoModelForCausalLM as M,AutoTokenizer as T;"
                    f"b=M.from_pretrained('{BASE}',dtype=torch.float16,device_map={{'':0}});PeftModel.from_pretrained(b,'/snaps/{SNAPS[ep]}').merge_and_unload().save_pretrained('{m}');"
                    f"T.from_pretrained('{BASE}').save_pretrained('{m}')"], check=True)
    log = open(f"/out/p3/{ep}.log", "w") if os.makedirs("/out/p3", exist_ok=True) is None else None
    p = subprocess.run(["python", "-m", "brickexp.rollback", "--model", m, "--tag", f"E1_{ep}_rb10", "--out_dir", "/out/p3", "--rounds", "10"],
                       stdout=log, stderr=subprocess.STDOUT)
    vol.commit(); return f"{ep} exit {p.returncode}"

@app.local_entrypoint()
def main(ep: str = "ep5"):
    print(run.remote(ep))
