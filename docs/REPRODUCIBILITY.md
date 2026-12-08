# Reproducibility Guide

This repository supports three distinct levels of reproducibility. We explicitly separate what runs immediately on CPU from what requires external datasets, model weights, or GPU/Gurobi compute.

## Level A — Paper Reproduction (Immediate, CPU, < 15s)
Recompiles the V5 working paper and regenerates all 6 figures from frozen result artifacts in `results/v3/`.

```bash
pip install -r requirements-lock.txt
python paper/v5/make_figs_v5.py
cd paper/v5 && tectonic -X compile main.tex
```
**Expected output:**
- `paper/v5/figs/fig1_pipeline.{pdf,png}` through `fig6_delayed.{pdf,png}`
- `paper/v5/main.pdf` (12 pages; core text ends on page 9; 0 undefined citations/references)

**Common failure:** `tectonic: command not found` — install Tectonic (`https://tectonic-typesetting.github.io/`) or compile `paper/v5/main.tex` with `pdflatex` + `bibtex`.

## Level B — Analysis & Claim-Ledger Reproduction (Immediate, CPU, < 10s)
Recomputes all headline metrics, prompt-clustered bootstrap 95% CIs (10,000 resamples), denominators, and discrepancies directly from raw/frozen artifacts (`results/paper/`, `results/v3/`), and emits `paper/v5/CLAIM_LEDGER.tsv`.

```bash
python paper/v5/check_numbers.py
# Or run Level A + Level B together:
python scripts/reproduce_lite.py
```
**Expected output:**
- `All V5 checks passed! Wrote .../paper/v5/CLAIM_LEDGER.tsv (14 claims).`

**Common failure:** Running from outside the repository root can break relative paths if `cwd` is wrong; invoke from `RLtheLEGO/` root.

## Level C — Full Experiment Reproduction (Requires External Compute & Licenses)
Full end-to-end training, generation, and physics/VLM judging require:
1. **Base Models & Adapters:** `Qwen/Qwen2.5-1.5B-Instruct` (V1, E1) and `AvaLovelace/BrickGPT` (Llama-3.2-1B adapter for MECH-1). Local Qwen LoRA adapters are slated for public release by Dec 12 (`paper/v5/V6_BACKLOG.md`).
2. **Dataset:** StableText2Brick (`42,604` train / `4,785` test) — see `data/README.md`.
3. **Physics Solver:** `gurobipy >= 11` (tested with Gurobi `14.0.0`, requires a valid academic or commercial Gurobi license).
4. **Hardware & Budget:**
   - **E1 SFT:** 5 epochs (`1,185` optimizer steps, `25.69M` input tokens, `max_len=3072`, effective batch 16) on Kaggle/Modal GPU (T4/L4/A10G class).
   - **M1/M2/dev30 Inference:** `2,160 + 252 + 540 = 2,952` Qwen generations + Gurobi equilibrium solves.
   - **MECH-1:** `60` test prompts × `9` CRN arms + `42` train prompts replication + `300` 4-view renders evaluated by blind VLM APIs (`claude-opus-5-5` and `Qwen2.5-VL-7B`).
