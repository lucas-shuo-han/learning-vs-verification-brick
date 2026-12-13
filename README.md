# When Learning and Verification Disagree

**An Empirical Study of Training–Inference Mismatch in Physically Constrained Generation**

Lucas Han, Bowen Deng, Chenyang Zhang, Zhenyan Zhu — UC Berkeley CS182/282A final project, December 2026.

- Paper: [`paper/paper.pdf`](paper/paper.pdf) (LaTeX source in [`paper/final/`](paper/final/))
- Trained LoRA checkpoints (ep1, ep5): [`checkpoints-v1` release](https://github.com/lucas-shuo-han/learning-vs-verification-brick/releases/tag/checkpoints-v1)
- BrickWright agent-distillation LoRA (Appendix E): [`brickwright-lora-v1` release](https://github.com/lucas-shuo-han/learning-vs-verification-brick/releases/tag/brickwright-lora-v1)
- Response to peer reviews: [`REVIEW_RESPONSE.md`](REVIEW_RESPONSE.md)
- The main reported numbers are listed in [`paper/final/evidence/CLAIM_LEDGER.tsv`](paper/final/evidence/CLAIM_LEDGER.tsv) together with the files they come from.

## What the paper finds

We fine-tune `Qwen2.5-1.5B-Instruct` to generate brick structures from text, one brick at a time, and pair it with a local check that rejects bricks with nothing directly beneath them. Training five epochs instead of one improves held-out loss and semantic alignment, but the physical-validity gain from the verifier shrinks by 12.2 percentage points (95% CI [−20.4, −3.7]). One reason is that 86.0% of training sequences place a temporarily unsupported brick on the way to a final structure that is stable. The local rule therefore conflicts with valid data. At such prefixes the later checkpoint has fewer acceptable candidates, uses up its retry budget more often, and then falls back to unchecked placements. A separate study on BrickGPT shows the same trade-off between stability and recognizability. An offline replay suggests that delaying the connectivity check by two layers removes most false rejections.

## Repository layout

```text
paper/
  paper.pdf                 final paper
  final/                    LaTeX source, figures, bibliography
    evidence/               claim ledger, experiment registry, figure inventory, content map
    verify_v6_claims.py     checks the main reported numbers against the frozen results (CPU, seconds)
  v5/                       earlier working paper and its figure scripts (archived)
results/
  v3/                       main experiments: E1 training curves, M1/M2, data audit, rule ablation,
                            MECH-1 (BrickGPT), delayed connectivity, fallback audits (bc00*)
  exp_wo001/                fixed-prefix recoverability (600 prefixes), live-rollout (a1) and fallback (m4) analyses
  brickwright/            Appendix E code, run records, training logs and offline figure/table reproduction
  distill_sft/              distillation of 96 validator-guided trajectories into Qwen2.5-1.5B
  paper/                    early SFT pilots (V1) and recognition judgments
brickexp/, tools/           training, sampling, and Gurobi static-equilibrium evaluation code
configs/                    experiment configurations
data/                       training targets, evaluation prompts, and how to get StableText2Brick
docs/                       reproduction levels and experiment reference
```

## Reproducing the results

There are three levels.

**Level A: check the numbers (CPU, under a minute).**

```bash
pip install -r requirements-lock.txt
python paper/final/verify_v6_claims.py      # expects: 36 PASS, 0 FAIL
```

**Level B: rebuild the paper.**

```bash
cd paper/final
pdflatex main && bibtex main && pdflatex main && pdflatex main
```

**Level C: rerun the experiments (GPU and a Gurobi license).** Training, sampling, and evaluation code is in `brickexp/` and `tools/`, configurations are in `configs/`, and the step-by-step guide is in [`docs/REPRODUCIBILITY.md`](docs/REPRODUCIBILITY.md). The fixed-prefix study runs as a Kaggle kernel (`results/exp_wo001/kaggle_kernel_main/`) on the manifest in `results/exp_wo001/manifest/`; `results/exp_wo001/analyze.py` turns its raw output into the tables and figure.

## Where each result comes from

| Paper item | Data | Script |
|---|---|---|
| Training curve (Fig. 2) | `results/v3/loss/train_loss_E1.tsv`, `results/v3/val_loss_E1.json` | `paper/v5/make_figs_v5.py` |
| M1/M2 verification results (Fig. 3) | `results/v3/analysis/per_sample.tsv`, `results/v3/eval1_historical_reevaluation/` | `paper/v5/make_figs_v5.py` |
| Training-data audit, rule ablation (Fig. 5) | `results/v3/data_audit/`, `results/v3/physics_rule_ablation/` | `paper/v5/make_figs_v5.py` |
| Fixed-prefix recoverability (Fig. 6) | `results/exp_wo001/main_out/`, `results/exp_wo001/manifest/` | [Run the Figure 6 analysis](docs/REPRODUCIBILITY.md#figure-6) |
| Live rollouts and fallback (Table 2) | `results/exp_wo001/a1/`, `results/exp_wo001/m4/`, `results/v3/bc002_fallback_audit/` | `paper/final/verify_v6_claims.py` |
| BrickGPT decoding study (Fig. 4) | `results/v3/mech1/` | `paper/v5/make_figs_v5.py` |
| Delayed connectivity (Fig. 7, offline only) | `results/v3/next/delayed.json` | `paper/v5/make_figs_v5.py` |
| BrickWright combinations (Fig. 8, Table 5) | `results/brickwright/icl/` | `results/brickwright/reproduce.py` |
| BrickWright distillation (Fig. 9, Tables 6–8) | `results/brickwright/distillation/` | `results/brickwright/reproduce.py` |
| Early SFT pilots, agent distillation (Appendix D) | `results/paper/`, `results/distill_sft/` | `paper/final/verify_v6_claims.py` |

For [BrickWright (Appendix E)](results/brickwright/README.md), run `python results/brickwright/reproduce.py` after installing the Level A dependencies. The script reads the saved records and writes Figures 8–9 and Tables 5–8 to `output/brickwright/` without model calls or training.

## Limits

All checkpoint comparisons come from a single five-epoch training run, so checkpoint and learning-rate schedule are confounded. Semantic alignment is measured with a calibrated OpenCLIP proxy rather than human labels. The delayed-connectivity result is an offline replay on reference sequences, not an online generation test. The full StableText2Brick dataset and third-party base models are not redistributed (see `data/README.md`).

## Citation

```bibtex
@misc{deng2026whenlearning,
  title  = {When Learning and Verification Disagree: An Empirical Study of Training--Inference Mismatch in Physically Constrained Generation},
  author = {Han, Lucas and Deng, Bowen and Zhang, Chenyang and Zhu, Zhenyan},
  year   = {2026},
  note   = {UC Berkeley CS182/282A final project}
}
```
