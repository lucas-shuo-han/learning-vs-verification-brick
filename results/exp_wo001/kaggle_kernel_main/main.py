#!/usr/bin/env python
"""EXP-WO-001 fixed-prefix proposal audit on Kaggle (T4).

Inputs (dataset_sources):
  lucasshuohan/brickexp-rule-ablation : brickexp/, vendor/, snaps/snap_237, snaps/snap_1185 (same as abl-s2)
  lucasshuohan/brickexp-wo001         : audit_gpu.py, manifest/prefixes_{pilot,main}.jsonl
                                        [+ snaps/snap_474, snap_711, snap_948 only if EXTRA is used]
Mode: MODE constant below ("pilot" | "main"); a CLI arg --pilot/--main overrides it for local dry runs.
Per checkpoint: merge LoRA (CPU, fp16) -> stage nll (HF) -> stage sample (vLLM), each a separate process.
Outputs in /kaggle/working/raw/: nll_<ck>.jsonl, sample_<ck>.jsonl, meta_*.json; plus progress.log, FINAL.json.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

MODE = "main"           # edit to "main" for the frozen main run (see PROTOCOL.md section 7)
EXTRA = False           # True -> also 474/711/948 (requires those snaps in brickexp-wo001)
if "--main" in sys.argv:
    MODE = "main"
if "--pilot" in sys.argv:
    MODE = "pilot"
CKPTS = ["237", "1185"] + (["474", "711", "948"] if EXTRA else [])
BASE = "Qwen/Qwen2.5-1.5B-Instruct"
K = 32
GPU_BUDGET_MIN = 150 if MODE == "main" else 60

OUT = Path(os.environ.get("WO_OUT", "/kaggle/working"))
TMP = Path(os.environ.get("WO_TMP", "/kaggle/temp"))
IN_ROOT = Path(os.environ.get("WO_INPUT_ROOT", "/kaggle/input"))
REPO = TMP / "repo"
T0 = time.time()


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[%7.1fs] %s" % (time.time() - T0, msg), flush=True)
    with open(OUT / "progress.log", "a", encoding="utf-8") as f:
        f.write("%8.1f %s\n" % (time.time() - T0, msg))


def die(msg):
    log("FATAL", msg)
    (OUT / "error.txt").open("a").write(msg + "\n")
    raise SystemExit("FATAL: " + msg)


def sh(cmd, tag, cwd=None):
    t = time.time()
    log("$", " ".join(map(str, cmd))[:400])
    with open(OUT / f"{tag}.log", "w", encoding="utf-8") as f:
        rc = subprocess.run(list(map(str, cmd)), stdout=f, stderr=subprocess.STDOUT, cwd=cwd).returncode
    tail = (OUT / f"{tag}.log").read_text(encoding="utf-8", errors="replace")[-1500:]
    log(f"{tag}: rc={rc} {time.time() - t:.0f}s"); log(tail)
    if rc:
        die(f"{tag} failed rc={rc}")
    return tail


def find(pred, what):
    level = [IN_ROOT]
    for _ in range(4):
        nxt = []
        for d in level:
            try:
                kids = sorted(p for p in d.iterdir() if p.is_dir())
            except OSError:
                continue
            for c in kids:
                if pred(c):
                    log(what, "at", c); return c
            nxt += kids
        level = nxt
    die(f"{what} not found under {IN_ROOT}")


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    OUT.mkdir(parents=True, exist_ok=True); TMP.mkdir(parents=True, exist_ok=True)
    log("MODE", MODE, "CKPTS", CKPTS, "K", K)
    log("nvidia-smi", subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True).stdout.strip())
    code_root = find(lambda c: (c / "brickexp").is_dir() and (c / "snaps").is_dir(), "code dataset")
    wo_root = find(lambda c: (c / "audit_gpu.py").is_file() and (c / "manifest").is_dir(), "wo001 dataset")
    manifest = wo_root / "manifest" / f"prefixes_{MODE}.jsonl"
    meta = json.loads((wo_root / "manifest" / "manifest_meta.json").read_text())
    if sha(manifest) != meta["sha256"][manifest.name]:
        die("manifest sha256 mismatch vs manifest_meta.json (frozen manifest altered?)")
    snap_dir = {ck: next((r / "snaps" / f"snap_{ck}" for r in (code_root, wo_root)
                          if (r / "snaps" / f"snap_{ck}" / "adapter_model.safetensors").is_file()), None) for ck in CKPTS}
    miss = [ck for ck, p in snap_dir.items() if p is None]
    if miss:
        die(f"adapters missing for {miss}")
    if REPO.exists():
        shutil.rmtree(REPO)
    for sub in ("brickexp", "vendor"):
        shutil.copytree(code_root / sub, REPO / sub, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    shutil.copy(wo_root / "audit_gpu.py", REPO / "audit_gpu.py")
    os.environ.update(HF_HOME=str(TMP / "hf"), TOKENIZERS_PARALLELISM="false", PYTHONUNBUFFERED="1")
    # identical support rule check as abl-s2 (deterministic, before any GPU work)
    sys.path.insert(0, str(REPO))
    from brickexp.brick_reject import local_check
    occ = {(5, 5, 0)}
    assert local_check("1x1 (0,0,1)", occ, True)[0] == "unsupported"
    assert local_check("1x1 (5,5,1)", occ, True)[0] is None
    assert local_check("1x1 (5,5,0)", occ, True)[0] == "collision"
    log("rule check OK")
    sh([sys.executable, "-m", "pip", "install", "-q", "vllm", "peft", "networkx", "numpy"], "pip")
    subprocess.run([sys.executable, "-m", "pip", "uninstall", "-y", "-q", "torchao"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    sh([sys.executable, "-c", "import vllm,peft,transformers,torch;print(vllm.__version__,peft.__version__,transformers.__version__,torch.__version__)"], "deps_versions")
    raw = OUT / "raw"; done = []
    for ck in CKPTS:
        if (time.time() - T0) / 60 > GPU_BUDGET_MIN:
            log("budget stop before", ck); break
        m = TMP / f"merged_{ck}"
        if not (m / "config.json").is_file():
            code = ("import torch\nfrom peft import PeftModel\nfrom transformers import AutoModelForCausalLM as M, AutoTokenizer as T\n"
                    f"B={BASE!r}\ntry:\n    b=M.from_pretrained(B, dtype=torch.float16)\nexcept TypeError:\n    b=M.from_pretrained(B, torch_dtype=torch.float16)\n"
                    f"PeftModel.from_pretrained(b, {str(snap_dir[ck])!r}).merge_and_unload().save_pretrained({str(m)!r})\n"
                    f"T.from_pretrained(B).save_pretrained({str(m)!r})\nprint('merged ok')\n")
            sh([sys.executable, "-c", code], f"merge_{ck}")
        for st in ("nll", "sample"):
            sh([sys.executable, REPO / "audit_gpu.py", "--stage", st, "--model", m, "--ckpt", ck, "--manifest", manifest,
                "--out", raw, "--K", K, "--repo", REPO], f"{st}_{ck}", cwd=REPO)
        shutil.rmtree(m, ignore_errors=True)  # keep /kaggle/temp small
        done.append(ck)
    n_rows = {f.name: sum(1 for _ in open(f)) for f in sorted(raw.glob("*.jsonl"))}
    (OUT / "FINAL.json").write_text(json.dumps({"mode": MODE, "ckpts_done": done, "ckpts_planned": CKPTS, "rows": n_rows,
                                                "manifest_sha256": sha(manifest), "wall_min": round((time.time() - T0) / 60, 1)}, indent=1))
    log("ALL DONE", done, n_rows)


if __name__ == "__main__" and os.environ.get("WO_NO_RUN") != "1":
    main()
