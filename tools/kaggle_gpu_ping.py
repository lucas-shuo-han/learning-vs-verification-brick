"""Push a 20-line Kaggle GPU ping kernel on a chosen accelerator to see whether the queue moves.

  python tools/kaggle_gpu_ping.py --accel NvidiaTeslaP100 --slug brickexp-gpu-ping-p100
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

STAGE = Path(__file__).resolve().parent.parent / "dist" / "kaggle_ablation"

CODE = '''
import subprocess, sys, json
out = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
                     capture_output=True, text=True)
print("GPU:", out.stdout.strip() or out.stderr.strip())
try:
    import torch
    print("torch", torch.__version__, "cuda", torch.cuda.is_available())
except Exception as e:
    print("no torch", e)
'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--accel", default="NvidiaTeslaP100")
    ap.add_argument("--slug", default="brickexp-gpu-ping")
    a = ap.parse_args()
    d = STAGE / f"ping_{a.slug}"
    d.mkdir(parents=True, exist_ok=True)
    (d / "main.py").write_text(CODE)
    (d / "kernel-metadata.json").write_text(json.dumps({
        "id": f"lucasshuohan/{a.slug}", "title": a.slug, "code_file": "main.py", "language": "python",
        "kernel_type": "script", "is_private": True, "enable_gpu": True, "enable_internet": True,
        "dataset_sources": [], "competition_sources": [], "kernel_sources": [],
        "machine_shape": a.accel}, indent=1))
    print(subprocess.run(["kaggle", "kernels", "push", "-p", str(d), "--accelerator", a.accel],
                         capture_output=True, text=True).stdout)


if __name__ == "__main__":
    main()
