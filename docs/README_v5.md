# When Learning and Verification Disagree: An Empirical Study of Training鈥揑nference Mismatch in Physically Constrained Generation

**Authors:** Bowen Deng, Lucas Han, Chenyang Zhang, Zhenyan Zhu (University of California, Berkeley)

**Central Research Question:** *How do supervised fine-tuning and test-time verification interact in physically constrained generation, and what explains their observed failure to improve task performance together?*

---

## Summary of Findings

In constrained generation, stronger learned weights and test-time verification are commonly expected to act complementarily. We test this assumption in text-to-brick assembly on a $20^3$ grid, evaluating rigid-block equilibrium (`P-frozen`) separately from semantic recognisability:

1. **Discovery (Learning $\times$ Verification):** Across 2,160 seeded generations from a Qwen2.5-1.5B LoRA model (`M1`: 90 prompts $\times$ 2 checkpoints $\times$ 4 rejection budgets $B \in \{0,1,10,50\} \times 3$ seeds), extending SFT from 1 to 5 epochs improves held-out token cross-entropy (`0.247 -> 0.203`) and calibrated OpenCLIP recognition (`+23.0 pp` at $B{=}0$), yet **reduces** the physical-validity gain from verification (`+39.6 pp` at ep1 vs. `+27.4 pp` at ep5; interaction $I_P = -12.2\text{ pp}$ `[-20.4, -3.7]`), while proxy-defined joint success remains $\le 6.3\%$.
2. **Diagnosis & Exploratory Intervention:** Replaying all 3,789 retained E1 training targets reveals that **86.0% (3,260/3,789)** contain at least one placement rejected by our local per-brick support rule, even though 100/100 sampled targets pass final Gurobi equilibrium. Disabling that rule on an exploratory 30-prompt development set (`dev30`, 540 outputs) flips $I_P$ by `+22.2 pp [8.9, 35.6]` while collapsing absolute $B{=}50$ validity due to floating bricks (`110/180`).
3. **Independent Mechanistic Evidence (`MECH-1`):** On fixed official BrickGPT (60 unseen test prompts, 9 CRN arms), enforcing the per-brick support rule raises Stable-and-EOS completion from `28.3%` (`17/60`, arm `H`) to `91.7%` (`55/60`, arm `S`, `+63.3 pp [50.0, 76.7]`) while lowering blind VLM 21-way identification by `13 pp [-22, -5]` and Reviewer B caption match by `-0.48 [-0.73, -0.25]`. Across all 42,604 StableText2Brick training structures, `37,146 (87.2%)` contain at least one support-rule violation.

---

## Experimental Lines

| Line | Model / Adapter | Eval Split | Key Scope |
|---|---|---|---|
| **V1** | `Qwen2.5-1.5B-Instruct` LoRA (1 epoch) | 90 test, 28 newcat | Initial distillation pilot (`0/82` blind VLM on valid outputs) |
| **E1 (M1 / M2 / dev30)** | `Qwen2.5-1.5B-Instruct` LoRA (ep1 vs. ep5) | 90 test (`M1`), 42 test (`M2`, $B \in \{0,50\}$), 30 dev (`dev30`) | Checkpoint $\times$ budget interaction & rule ablation |
| **MECH-1** | Official `BrickGPT` (`Llama-3.2-1B`, fixed) | 60 unseen test, 42 train | Independent 9-arm CRN attribution & blind VLM study |

Results are never pooled across Qwen (V1/E1) and BrickGPT (MECH-1). See [`docs/EXPERIMENTS.md`](docs/EXPERIMENTS.md) for full details.

---

## Repository Structure

```text
RLtheLEGO/
鈹溾攢鈹€ README.md                  # Project overview & quick-start
鈹溾攢鈹€ CITATION.cff               # Citation metadata
鈹溾攢鈹€ LICENSE                    # MIT License
鈹溾攢鈹€ Makefile                   # Executable reproduction targets
鈹溾攢鈹€ environment.yml            # Conda environment specification
鈹溾攢鈹€ requirements-lock.txt      # Pinned CPU reproduction dependencies
鈹溾攢鈹€ configs/{v1,e1,mech1}/     # Declarative YAML experiment configs
鈹溾攢鈹€ data/README.md             # StableText2Brick acquisition & split manifests
鈹溾攢鈹€ docs/
鈹?  鈹溾攢鈹€ REPRODUCIBILITY.md     # Levels A / B / C reproduction guide
鈹?  鈹斺攢鈹€ EXPERIMENTS.md         # Experimental-line reference
鈹溾攢鈹€ paper/v5/
鈹?  鈹溾攢鈹€ main.tex / main.pdf    # V5 working paper source and compiled PDF
鈹?  鈹溾攢鈹€ refs.bib               # Bibliography
鈹?  鈹溾攢鈹€ check_numbers.py       # Numerical verification & CLAIM_LEDGER.tsv generator
鈹?  鈹溾攢鈹€ make_figs_v5.py        # Reproducible figure generator (Figs. 1-6)
鈹?  鈹溾攢鈹€ CLAIM_LEDGER.tsv       # 14 audited claims with sources & CIs
鈹?  鈹溾攢鈹€ REVIEW_RESPONSE_V5.md  # First-round reviewer response matrix
鈹?  鈹斺攢鈹€ poster/                # 3-page poster & oral brief
鈹溾攢鈹€ results/                   # Frozen raw/summary artifacts (results/v3/, results/paper/)
鈹溾攢鈹€ scripts/reproduce_lite.py  # End-to-end Level A+B reproduction script
鈹斺攢鈹€ brickexp/ & tools/         # Training, inference, and Gurobi evaluation codebase
```

---

## Installation & Quick-Start Reproduction

### Level A & B (Immediate CPU Reproduction, < 20s)
```bash
pip install -r requirements-lock.txt
python paper/v5/check_numbers.py      # Verifies 14 claims -> paper/v5/CLAIM_LEDGER.tsv
python paper/v5/make_figs_v5.py       # Regenerates Figs. 1-6 in paper/v5/figs/
cd paper/v5 && tectonic -X compile main.tex
# Or run all steps together:
python scripts/reproduce_lite.py
# Or with Make:
make verify && make figures && make paper
```

### Figure & Table Reproduction Mapping

| Artifact | Manuscript Location | Source Data | Generating Script |
|---|---|---|---|
| **Fig. 1** | 搂1 | `paper/v5/figs_data/gold_example.json` | `make_figs_v5.py` (`fig1`) |
| **Fig. 2** | 搂4.2 | `results/v3/loss/train_loss_E1.tsv`, `val_loss_E1.json` | `make_figs_v5.py` (`fig2`) |
| **Fig. 3 & Table 2** | 搂4.3 | `results/v3/analysis/per_sample.tsv`, `eval1_historical_reevaluation/` | `make_figs_v5.py` (`fig3`), `check_numbers.py` |
| **Fig. 4** | 搂5.2鈥?.3 | `results/v3/data_audit/`, `physics_rule_ablation/per_sample.tsv` | `make_figs_v5.py` (`fig4`), `check_numbers.py` |
| **Fig. 5 & Table 3** | 搂6 | `results/v3/mech1/main_final.jsonl`, `sem/analysis_sem_final.json` | `make_figs_v5.py` (`fig5`), `check_numbers.py` |
| **Fig. 6** | App. E | `results/v3/next/delayed.json` (**offline replay only**) | `make_figs_v5.py` (`fig6`), `check_numbers.py` |

---

## Datasets, Checkpoints, Compute & Limitations
- **Datasets & Checkpoints:** Raw StableText2Brick data and third-party model weights (`Qwen2.5-1.5B-Instruct`, `AvaLovelace/BrickGPT`) are not redistributed; see [`data/README.md`](data/README.md) and [`docs/REPRODUCIBILITY.md`](docs/REPRODUCIBILITY.md) for acquisition. Local Qwen LoRA adapters are slated for release by Dec 12.
- **Compute Requirements:** Level A & B run on any CPU in seconds. Level C (E1 5-epoch SFT, 2,952 Qwen rollouts, 9-arm MECH-1, and Gurobi 14.0.0 equilibrium solving) requires GPU compute, a Gurobi license, and VLM API access.
- **Known Limitations:** Single E1 training trajectory (3 generation seeds); OpenCLIP calibrated against machine judges rather than human labels; `dev30` intervention is exploratory on a previously inspected split; delayed-connectivity check (`Fig. 6`) is an offline replay only.

## Citation
See [`CITATION.cff`](CITATION.cff) or cite:
```bibtex
@misc{deng2026whenlearning,
  title={When Learning and Verification Disagree: An Empirical Study of Training--Inference Mismatch in Physically Constrained Generation},
  author={Deng, Bowen and Han, Lucas and Zhang, Chenyang and Zhu, Zhenyan},
  year={2026},
  note={UC Berkeley CS182/282A Working Paper V5}
}
```
