# Experimental Lines Overview

| Line | Model / Adapter | Training Data | Eval Split | Seeds | Physics Eval | Semantic Eval |
|---|---|---|---|---|---|---|
| **V1** | `Qwen2.5-1.5B-Instruct` LoRA | A (4k), B/C (4,852; 304 steps) | 90 test, 28 newcat | 2 train | Historical V1 Gurobi | Blind VLM (valid only; 82 judged) |
| **E1 (M1)** | `Qwen2.5-1.5B-Instruct` LoRA | 3,789 retained (ep1 / ep5) | 90 test (15 classes) | 1 train, 3 gen | EVAL-1 `P-frozen` | Calibrated OpenCLIP proxy |
| **E1 (M2)** | `Qwen2.5-1.5B-Instruct` LoRA | Same E1 (ep5 only) | 42 test (21 classes) | 1 train, 3 gen | `P-frozen` ($B \in \{0,50\}$ only) | Calibrated OpenCLIP proxy |
| **E1 (dev30)** | `Qwen2.5-1.5B-Instruct` LoRA | Same E1 (ep1 / ep5) | 30 dev (`p4_val30.jsonl`) | 1 train, 3 gen | `P-frozen` (exploratory) | OpenCLIP (exploratory) |
| **MECH-1** | Official BrickGPT (`Llama-3.2-1B`) | Fixed official adapter | 60 test, 42 train | 1 gen (CRN) | `P-frozen` (`STABLE` & `EOS`) | 2 blind VLMs on all 300 renders |

## Key Methodological Boundaries
- **Never pool Qwen (V1/E1) and BrickGPT (MECH-1):** Different base models, training corpora, and inference implementations.
- **Per-brick support rule vs. `P-frozen`:** The support rule is a local step-by-step heuristic (`z > 0` requires $\ge 1$ occupied voxel at `z - 1`); `P-frozen` (`tol=1e-6`) is the final-structure Gurobi static rigid-block equilibrium solver.
- **Offline delayed replay (`fig6_delayed`):** Evaluated offline on 3,000 gold training sequences and 60 `H`-arm outputs; never implemented as a live sampler.
