# Reproducibility guide

Run every command from the repository root.

## Level A: check the numbers (CPU, about a minute)

```bash
pip install -r requirements-lock.txt
python paper/final/verify_v6_claims.py
```

Expected last line: `SUMMARY Counter({'PASS': 36, 'INFO': 14})`. The script compares the reported numbers with the frozen results in `results/`. It does not check the wording of the paper.

`python paper/v5/make_figs_v5.py` redraws the data panels for Figures 1–5 and 7. The published figures, including Figure 6, use the same data with different styling. The final styling code is unavailable.

### Figure 6

Run this command from the repository root to analyze the saved proposals for all 600 prefixes on CPU. No model generation is needed.

```bash
python results/exp_wo001/analyze.py \
  --raw results/exp_wo001/main_out/raw \
  --manifest results/exp_wo001/manifest/prefixes_main.jsonl \
  --out results/exp_wo001/reproduced
```

Open `fig_wo001.pdf` or `fig_wo001.png` in `results/exp_wo001/reproduced/`. The same directory contains `metrics.json`, `per_prefix.tsv` and `main_table.md`. Compare the table with the [saved analysis](../results/exp_wo001/main_analysis/main_table.md).

### Appendix E (BrickWright)

```bash
python results/brickwright/reproduce.py
```

This separate offline check reads the selected run receipts, saved images, split records, settings and loss logs. It produces Figures 8–9 and Tables 5–8 under `output/brickwright/`. See the [per-item map and scope](../results/brickwright/README.md). No Level C setup is needed.

## Level B: rebuild the PDF

```bash
cd paper/final
pdflatex main && bibtex main && pdflatex main && pdflatex main
```

## Level C: rerun the experiments

This needs a CUDA GPU, the commented packages in `requirements-lock.txt` plus `vllm` and `open_clip_torch`, and a Gurobi license (we used 14.0.0). We have not rerun this level end to end from a clean clone.

1. **BrickGPT code.** The solver and checker import the official package:

   ```bash
   git clone https://github.com/AvaLovelace1/BrickGPT vendor/BrickGPT
   ```

2. **Data.** `data/e1_train_4000.jsonl` holds the 4,000 sampled training targets, of which 211 exceed the length limit. `data/splits/` holds the M1, M2 and dev30 prompts. `python -m brickexp.data` downloads the full StableText2Brick dataset from Hugging Face.

3. **Checkpoints.** Download the ep1 and ep5 LoRA adapters from the [`checkpoints-v1` release](https://github.com/lucas-shuo-han/learning-vs-verification-brick/releases/tag/checkpoints-v1), or retrain:

   ```bash
   python -m brickexp.train_sft --model Qwen/Qwen2.5-1.5B-Instruct --out runs/e1 \
     --data_jsonl data/e1_train_4000.jsonl --epochs 5 --lr 2e-4 --rank 16 \
     --bs 2 --grad_accum 8 --max_len 3072 --seed 0 --snap_steps 237
   ```

4. **Qwen generations (M1 and M2).** Each released adapter is a zip; unpack it under `checkpoints/`, then merge and sample. Repeat for both checkpoints, budgets 0, 1, 10, 50 and seeds 0, 1, 2:

   ```bash
   python tools/merge_adapter.py checkpoints/ep1 merged/ep1
   python -m brickexp.brick_reject --model merged/ep1 --arm budget --budget 50 --seed 0 \
     --eval_jsonl data/splits/eval90.jsonl --out_dir runs --tag m1_snap_237_B50_s0
   ```

   Our own raw generations are in `results/v3/eval_m1_*.jsonl` and `results/v3/eval_m2_*.jsonl`.

5. **Scoring.** `results/v3/pipeline.py` runs the Gurobi check, rendering, and OpenCLIP scoring (`gurobi`, `render`, `clip`), and `results/v3/analyze_m.py` builds the tables.

6. **Other experiments.**

   | Experiment | Code |
   |---|---|
   | Support-rule ablation (dev30) | `tools/kaggle_rule_ablation.py`, `results/v3/physics_rule_ablation/` |
   | Fixed-prefix probe | `results/exp_wo001/kaggle_kernel_main/`, `results/exp_wo001/analyze.py` |
   | BrickGPT decoding study | `results/v3/mech1/run.py`, `phys.py`, `sem/` |
   | Delayed connectivity | `results/v3/next/delayed.py` |

Scripts that need absolute paths read the repository root from `BRICK_ROOT` and default to the current directory.

## Tests

`pytest` needs `vendor/BrickGPT` (step 1) and its dependencies; without it, the checker tests cannot be imported.
