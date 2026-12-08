# Data Acquisition and Split Manifests

## 1. Upstream Dataset
- **StableText2Brick** (Pun et al., 2025; ShapeNet-derived 21 object categories, 5 GPT-4o captions per structure):
  - Full split sizes: **42,604** training structures / **4,785** test structures (`47,389` total; `5,097,330` total bricks).
  - Sequences are serialized bottom-up by `voxel2brick` (`z` non-decreasing); these are static dataset serializations, not genuine human construction trajectories.
  - Redistribution note: We do not redistribute raw third-party StableText2Brick weights or full raw dataset dumps here. Acquire the dataset via the official BrickGPT / StableText2Brick release (`AvaLovelace/BrickGPT` / Hugging Face dataset instructions in `tools/fetch_stabletext2brick.py`).

## 2. Evaluation Splits Used in V5
| Split Name | Prompt Count | Class Coverage | Primary Use | Artifact Manifest |
|---|---:|---|---|---|
| `eval90.jsonl` | 90 | 15 classes | V1 (A/B/C) & E1 M1 | `results/v3/analysis/per_sample.tsv` |
| `final42.jsonl` | 42 | 21 classes | E1 M2 (ep5 only, $B \in \{0,50\}$) | `results/v3/analysis/per_sample.tsv` |
| `p4_val30.jsonl` | 30 | dev subset | E1 `dev30` exploratory rule ablation | `results/v3/physics_rule_ablation/per_sample.tsv` |
| `main_final.jsonl` | 60 | 21 classes | MECH-1 fixed BrickGPT (9 CRN arms) | `results/v3/mech1/main_final.jsonl` |
| `train_final.jsonl` | 42 | 21 classes | MECH-1 train-split physics replication | `results/v3/mech1/` |

## 3. E1 Retained Training Subset
- Sampled `4,000` structures from StableText2Brick train (`seed=0`), dropped `211` exceeding `max_len=3072`, retaining **`3,789` structures** (`results/long_A/final/sft_A_long/train_log.json`).
- Note on provenance: The original training-run SHA hash was not saved; the 3,789 targets were reconstructed token-for-token against dataset rows (`results/v3/data_audit/audit_cheap.md`).
