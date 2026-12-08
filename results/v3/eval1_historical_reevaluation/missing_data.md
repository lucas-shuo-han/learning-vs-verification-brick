# EVAL-1 Missing, Blinded, Duplicate, and Excluded Data Log

Generated automatically by `s1_build_inventory.py`. No historical files or annotations were modified.

## 1. Audited Coverage Summary
- Total observation rows in `inventory.tsv`: **3940**
  - Tier 1 (Mandatory A/B/B_stop/C/D): **1139**
  - Tier 2 (Additional E): **2801**
- Valid geometry observations (reaching P-frozen Gurobi solve): **1669**
- Precheck-INDETERMINATE observations (rejected before Gurobi per FROZEN_PROTOCOL Step 2): **2271**
- Unique canonical valid geometries (`unique_structures.jsonl`): **1214** (Tier 1: **423**, Tier 2 additional only: **791**)

## 2. Per-Source Recoverability & Exceptions
- **A (`BC-002B`)**: 175/175 paired prefix + full structures recovered (`350` observations). Existing OpenCLIP ViT-B-32 scores (`clip_raw.json` = 350 entries, `prefix_full_semantics.tsv` = 175 rows) and all 350 frozen renders (`renders/*.png`) are intact. CLIP was NOT re-run.
- **B (`Physics Rule Ablation`)**: 540/540 observations recovered across all 18 `eval_ruleab_*.jsonl` runs (2 ckpts x 3 conds x 3 seeds x 30 prompts). Existing `per_sample.tsv`, `gurobi_ablation.json` (540), and `clip_ablation.json` (540) are complete.
- **B companion (`BC-002_stop`)**: All 175 non-empty stop-at-first-illegal-brick variants recovered from `boundaries.json` + `fallback_bricks.tsv` + `stop_gurobi.json`. The 180 `B=0` entries in `stop_gurobi.json` are excluded because `prefix_n == 0` (empty fallback boundary).
- **C (`BC-003`)**: All 20 picked pairs (`40` prefix/full observations) linked cleanly to `BC-002B` via `key`. Pairs `P01..P09` carry existing human judgements from `BC003_OBSERVED_DECODED.tsv`. **Pairs `P10..P20` remain strictly `BLIND_UNDECODED`** per EVAL-1 non-interference rule; raw blind human files were not decoded or modified.
- **D (`SR-001`)**: All 13 `demo_runs/*.json` (with 13 PNG renders), 20 `s7_selected20.jsonl` test reference structures, and 1 `s9_case.json` (`8b7893bb`) recovered (34 observations total). Note: `s11_demo_eval.json` historically evaluated the 10 default-budget (`r=5`) demo runs under `P-official` (`> 0`), while the 3 `r=100` runs (`demo_P02_r100`, `demo_P07_r100`, `demo_ex_table_r100`) lacked historical `s11_demo_eval.json` entries (recovered now under `P-frozen` and `P-official`).
- **E (`V3_M1`, `V3_M2`, `V3_smoke`, `ref_brickgpt`, `V2_e90_r32t`)**:
  - `V3_M1`: 2,160/2,160 observations recovered (`24` files x `90` prompts), all 2,160 in `gurobi_v2.json` and `clip.json`, with 2,160 PNG renders in `results/v3/img/`. Historical `gurobi_v2.json` used `NumericFocus=3` and 30s timeout.
  - `V3_M2`: 252/252 observations recovered (`6` files x `42` prompts), all 252 in `gurobi_v2.json` and `clip.json`, with 252 PNG renders in `results/v3/img/`.
  - `V3_smoke`: 29/29 observations recovered across 7 `results/v3/*smoke*.jsonl` files (`brickgpt_smoke_raw/full` 4, `eval_smoke_snap_1185_*` 20, `eval_smokewhole_*` 5). No unified historical Gurobi summary JSON existed for smoke runs.
  - `ref_brickgpt`: 90/90 observations recovered from `results/ref_brickgpt/runs/ref_brickgpt_b0_connectivity.gurobi.jsonl`. The sibling `.jsonl` file (pre-Gurobi copy of identical 90 runs) is skipped to avoid double counting.
  - `V2_e90_r32t`: 270/270 observations recovered across `eval_e90_ep5_r32t_s0/1/2.jsonl`, paired with `results/v2/recog_p8/gurobi_items.json` (which tested the 137 connectivity-valid items and yielded `129/270` historical Gurobi valid).

## 3. Explicitly Excluded Historical Directories (Out-of-Scope)
- `results/v2/p4/eval_st1_*` (1,535 rows): train-split ST1 self-training generations.
- `results/v2/p4/eval_dev30_*`, `eval_val30_*`, `eval_smoke*`, `results/v2/p3/*`: superseded V2 tuning/ablation runs.
- `results/v2/d1/*`, `results/v2/st1/*`, `results/v2/recog*`: recognition judge archives (reference D1 or ST1 train-split).
- `results/v3/data_audit/*`: training-dataset (`mix/A.jsonl`, etc.) data-hygiene audit scripts/artifacts.
