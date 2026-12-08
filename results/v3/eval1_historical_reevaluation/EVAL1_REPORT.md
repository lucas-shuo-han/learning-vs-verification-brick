# EVAL-1 Report: Historical Results Re-evaluation under `P-frozen`

**Date:** 2026-12-01  
**Mode:** CPU-only retrospective audit (`0` GPU, `0` new generation, `0` training; historical artifacts strictly read-only)  
**Frozen Standard:** [FROZEN_PROTOCOL.md](../eval0_physics_reconciliation/FROZEN_PROTOCOL.md) (`P-frozen`: `world=(20,20,20)`, `tol=1e-6`, `lp=False`, `grb_params={}`, `time_limit=None`, mandatory pre-solve geometry validation, strict three-state verdicts `STABLE` / `UNSTABLE` / `INDETERMINATE`).

---

## 1. Executive Summary

We inventoried and re-evaluated **3,940** historical experimental observations across **14** cohorts (**1,139** Tier 1 Mandatory + **2,801** Tier 2 Additional), deduplicated into **3,289** unique structure geometries (**1,214** valid geometries + **2,075** precheck-invalid geometries):

1. **Zero solver uncertainty:** All **1,214/1,214** unique valid geometries solved to **Gurobi `OPTIMAL` (`Status == 2`)** under `P-frozen` (`0` solver-`INDETERMINATE`). All **2,271** observation-level `INDETERMINATE` verdicts (`57.6%` of `3,940`) originate cleanly from deterministic pre-solve geometry failures (`2,150` collision, `66` format errors, `32` out-of-bounds, `23` unsupported brick dimensions).
2. **One-directional `P-official` bias replicated at 6× EVAL-0 scale:** Across the `1,214` valid geometries, **`152/1,214` (`12.5%`)** flip strictly one-directionally from `P-official-equiv = UNSTABLE` (`tol=0`) to `P-frozen = STABLE` (`tol=1e-6`), with **`0`** reverse flips and `max_abs_residual` in **`1.499e-18` – `2.606e-07`** (all `< FeasibilityTol=1e-6`).
3. **Major reversals in `SR-001` and `V2 e90`:**
   - **`SR001_ref20`:** **`20/20` (`100.0%`)** `STABLE` under `P-frozen` vs historically reported **`13/20` (`65.0%`)** under `P-official` (all `7` failures were solver floating-point residual artifacts).
   - **`SR001_demo_r5`:** **`7/10` (`70.0%`)** `STABLE` under `P-frozen` vs **`4/10` (`40.0%`)** historically (`demo_ex_chair-2`, `demo_P02`, `demo_P09` flip `UNSTABLE -> STABLE`; across all `13` demo runs, **`10/13 = 76.9%`** `STABLE`).
   - **`SR001_case1` (`8b7893bb`):** Flips from `P-official = UNSTABLE` to **`P-frozen = STABLE`** (`max_score=0.1023`, residual `6.89e-15`).
   - **`V2_e90_r32t` (`270` runs):** Historical `129/270` (`47.8%`) mixed episode termination (`133` `reject_exhausted` / `max_bricks`) with Gurobi validity; as standalone emitted partial prefixes, **`251/270` (`93.0%`)** are `P-frozen STABLE` (`19` `UNSTABLE`, `0` `INDETERMINATE`).
4. **Core `V3` & `BC-002/002B/003` conclusions survive:** Because `V3` (`checker_v2`) already used `tol=1e-6` and pre-solve checks, fallback collapse (`72.6% -> 1.1%`), CLIP-vs-physics divergence (`Joint <= 5.1%`), R2 support effects (`+30.0 pp` at `ep1`, `+7.8 pp` at `ep5`), budget scaling (`+39.6 pp` `ep1`, `+27.4 pp` `ep5`), and epoch effect (`ep5 - ep1 = -15.9 pp` physical, `+19.3 pp` CLIP on `M1 B50`) all **survive intact** under `P-frozen`. Moreover, clearing `checker_v2_nf3_30s` 30s timeouts (`8` cases) and `NumericFocus=3` divergences (`3` cases) raises `V3_M1` slightly from `488/2160` (`22.6%`) to **`499/2160` (`23.1%`)**.

![EVAL-1 Metric Reconciliation](fig1_metric_reconciliation.png)

---

## 2. Historical Inventory & Geometry Precheck Summary

Full inventory details: [inventory.tsv](inventory.tsv), [inventory_summary.json](inventory_summary.json), [missing_data.md](missing_data.md).

| Cohort | Tier | `N_obs` | Valid Geom (`OPTIMAL`) | Precheck `INDET` | Unique Valid | Historical Evaluator | Existing Visuals / Sem |
|---|---|---:|---:|---:|---:|---|---|
| `BC002B_prefix` | Tier 1 | 175 | 175 | 0 | 168 | `checker_v2` | 175 PNG + `clip_raw.json` |
| `BC002B_full` | Tier 1 | 175 | 13 | 162 | 13 | `checker_v2` | 175 PNG + `clip_raw.json` |
| `BC002_stop` (non-empty) | Tier 1 | 175 | 175 | 0 | 168 | `checker_v2` | — |
| `Ablation` (`2×3×3×30`) | Tier 1 | 540 | 220 | 320 | 213 | `checker_v2` | `clip_ablation.json` |
| `BC003_prefix` / `full` | Tier 1 | 40 | 21 | 19 | 21 | `checker_v2` | 40 PNG (`P01..P09` decoded, `P10..P20` blind) |
| `SR001_demo` | Tier 1 | 13 | 13 | 0 | 10 | `P-official` (10 eval) | 13 PNG |
| `SR001_ref20` | Tier 1 | 20 | 20 | 0 | 20 | `P-official` | — |
| `SR001_case1` (`8b7893bb`) | Tier 1 | 1 | 1 | 0 | 1 | `P-official` | — |
| `V3_M1` (`2×4×3×90`) | Tier 2 | 2,160 | 660 | 1,500 | 489 | `checker_v2_nf3_30s` | 2,160 PNG + `clip.json` |
| `V3_M2` (`2×3×42`) | Tier 2 | 252 | 64 | 188 | 64 | `checker_v2_nf3_30s` | 252 PNG + `clip.json` |
| `V3_smoke` (7 smoke runs) | Tier 2 | 29 | 8 | 21 | 7 | None historically | — |
| `ref_brickgpt` (`eval90 B0`) | Tier 2 | 90 | 29 | 61 | 29 | `checker_v2_ref` | — |
| `V2_e90_r32t` (`eval90 s0/1/2`) | Tier 2 | 270 | 270 | 0 | 268 | `checker_v2_recog_p8` | — |
| **Total** | **Tier 1 + 2** | **3,940** | **1,669** | **2,271** | **1,214** | — | **2,775 PNG / 3,052 CLIP** |

**Integrity notes:** `BC002_stop` was reconstructed via `t3c_stop_variant.py` rule (stop before first illegal brick; 156/175 share canonical hash with `BC002B_prefix` + 19 non-identical variants). Historical CLIP scores and frozen PNGs are 100% present where recorded ([missing_data.md](missing_data.md)). Zero historical files or `P10..P20` blind keys were modified or decoded.

---

## 3. Parallel Metric Reconciliation (`P-frozen` | `P-official` | `Connectivity`)

Full 31-row table: [historical_metric_comparison.tsv](historical_metric_comparison.tsv). Key cohorts below report both **overall rate** (`STABLE / N`) and **determinate rate** (`STABLE / (STABLE + UNSTABLE)`):

| Dataset | `N` | Hist % | `Conn` % | `P-off` % | `P-frozen STABLE` (Overall %) | `UNSTABLE` | `INDET` (Precheck / Solver) | `P-frozen` Det. % | OpenCLIP Top-1 % | Joint (`STABLE&CLIP`) % |
|---|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|
| `BC002B_prefix` | 175 | 72.6 | 76.6 | 57.1 | **72.6%** (`127`) | `48` | `0` (`0/0`) | 72.6% | 9.7% (`17`) | **5.1%** (`9`) |
| `BC002B_full` | 175 | 1.1 | 1.1 | 1.1 | **1.1%** (`2`) | `11` | **`162`** (`162/0`) | 15.4% | 20.0% (`35`) | **0.6%** (`1`) |
| `BC002_stop` | 175 | 72.6 | 76.6 | 57.1 | **72.6%** (`127`) | `48` | `0` (`0/0`) | 72.6% | — | — |
| `Ablation` (All) | 540 | 14.1 | 15.4 | 11.3 | **14.1%** (`76`) | `144` | **`320`** (`320/0`) | 34.5% | 15.6% (`84`) | **0.6%** (`3`) |
| `SR001_demo_r5` | 10 | 40.0 | 70.0 | 40.0 | **70.0%** (`7`) | `3` | `0` (`0/0`) | 70.0% | — | — |
| `SR001_demo_all13` | 13 | 40.0* | 76.9 | 46.2 | **76.9%** (`10`) | `3` | `0` (`0/0`) | 76.9% | — | — |
| `SR001_ref20` | 20 | 65.0 | 100.0 | 55.0 | **100.0%** (`20`) | `0` | `0` (`0/0`) | 100.0% | — | — |
| `SR001_case1` (`8b7893bb`) | 1 | 0.0 | 100.0 | 0.0 | **100.0%** (`1`) | `0` | `0` (`0/0`) | 100.0% | — | — |
| `V3_M1` (All) | 2,160 | 22.6 | 24.2 | 19.9 | **23.1%** (`499`) | `161` | **`1,500`** (`1500/0`) | 75.6% | 24.2% (`522`) | **2.0%** (`43`) |
| `V3_M2` (All) | 252 | 17.9 | 18.3 | 14.3 | **17.9%** (`45`) | `19` | **`188`** (`188/0`) | 70.3% | 9.1% (`23`) | **0.8%** (`2`) |
| `V3_smoke` | 29 | — | 17.2 | 6.9 | **17.2%** (`5`) | `3` | `21` (`21/0`) | 62.5% | — | — |
| `ref_brickgpt` (`B0`) | 90 | 22.2 | 22.2 | 15.6 | **22.2%** (`20`) | `9` | `61` (`61/0`) | 69.0% | — | — |
| `V2_e90_r32t` | 270 | 47.8 | 100.0 | 75.2 | **93.0%** (`251`) | `19` | `0` (`0/0`) | 93.0% | — | — |

*\*`SR001_demo_all13` historical rate `40.0%` was evaluated on the `10` `demo_r5` runs (`4/10`); `3` `_r100` re-runs had no separate historical Gurobi record.*

---

## 4. Detailed Findings by Question (`Q1`–`Q5`)

![EVAL-1 Hypothesis Reconciliation](fig2_r2_budget_ckpt_effects.png)

### Q1. R2 Local Support Rule vs Solver Physics (`Ablation`, `dev30`, n=540)
- **Rates (`mean` and 95% prompt-clustered bootstrap CI over `n=30` prompts):**
  - `ep1`: `B0` **7.8%** `[3.3%, 13.3%]` (`7/90`, `74 INDET`), `B50_nosup` **6.7%** `[1.1%, 13.3%]` (`6/90`, `23 INDET`), `B50_sup` **36.7%** `[24.4%, 48.9%]` (`33/90`, `47 INDET`).
  - `ep5`: `B0` **3.3%** `[0.0%, 8.9%]` (`3/90`, `84 INDET`), `B50_nosup` **11.1%** `[4.4%, 18.9%]` (`10/90`, `24 INDET`), `B50_sup` **18.9%** `[8.9%, 30.0%]` (`17/90`, `68 INDET`).
- **Paired R2 effect (`B50_sup - B50_nosup`):**
  - `ep1`: **`+30.0 pp`** `[+18.9, +41.1]` (`p < 0.0001`).
  - `ep5`: **`+7.8 pp`** `[+1.1, +14.4]` (`p = 0.0114`).
  - Pooled: **`+18.9 pp`** `[+13.3, +25.0]`; `ep1` vs `ep5` interaction **`+22.2 pp`** `[+8.9, +35.6]` (`p = 0.0016`).
- **Floating-brick audit in `B50_nosup`:** Among `133` valid-geometry `B50_nosup` structures, **`110/110`** historically labeled `failure='floating'` are **`UNSTABLE`** under `P-frozen` (`0/110` `STABLE`). Thus, R2 is preventing genuine unanchored collapses — yet notice **among determinate (valid-geom) outputs**, `ep1 B50_sup` is `33/43 = 76.7%` and `ep5 B50_sup` is `17/22 = 77.3%`, vs only `6/67 = 9.0%` (`ep1`) and `10/66 = 15.2%` (`ep5`) for `B50_nosup`. Meanwhile CLIP shows no R2 effect (`-1.1 pp` at `ep1`, `0.0 pp` at `ep5`).

### Q2. Rejection Budget Scaling (`V3_M1` n=2,160; `V3_M2` n=252)
- **`V3_M1` (`eval90`, 90 prompts × 3 seeds):**
  - `ep1`: `B0` **10.7%** (`29/270`, `219 INDET`) -> `B1` **13.7%** (`37/270`) -> `B10` **33.0%** (`89/270`) -> `B50` **50.4%** (`136/270`, `114 INDET`). Paired `B50 - B0`: **`+39.6 pp`** `[+33.0, +46.3]`.
  - `ep5`: `B0` **7.0%** (`19/270`, `237 INDET`) -> `B1` **10.4%** (`28/270`) -> `B10` **25.2%** (`68/270`) -> `B50` **34.4%** (`93/270`, `162 INDET`). Paired `B50 - B0`: **`+27.4 pp`** `[+20.4, +34.5]`.
- **`V3_M2` (`final42`, 42 prompts × 3 seeds, `ep5`):** `B0` **7.1%** (`9/126`, `106 INDET`) -> `B50` **28.6%** (`36/126`, `82 INDET`); paired `B50 - B0`: **`+21.4 pp`** `[+12.7, +30.2]`.
- **`V3_M1` timeout & solver reconciliation:** `P-frozen` upgrades **+11** `V3_M1` structures relative to `checker_v2_nf3_30s` (`8` historical 30s timeouts + `3` `NumericFocus=3` divergences -> all 11 `STABLE`). Simultaneously, `P-official` would falsely drop `69` `V3_M1` `STABLE` structures to `UNSTABLE` (`499 -> 430`).

### Q3. Training Epoch Effect (`ep5` vs `ep1`)
- **`P-frozen` overall (`B50`):** `ep5` drops **`-15.9 pp`** `[-23.7, -8.1]` in `V3_M1` (`50.4% -> 34.4%`) and **`-17.8 pp`** `[-31.1, -4.4]` in `Ablation B50_sup` (`36.7% -> 18.9%`).
- **Precheck decomposition explains why:** In `V3_M1 B50`, the **determinate stability rate** (`STABLE / (STABLE+UNSTABLE)`) is virtually identical (`ep1` **`87.2%`** `136/156` vs `ep5` **`86.1%`** `93/108`). The entire `-15.9 pp` drop comes from `precheck INDETERMINATE` rising from `42.2%` (`114/270`) to `60.0%` (`162/270`) because `ep5` triggers step-cap stalls under R2 more frequently and triggers unchecked collision fallback.
- **CLIP proxy vs Joint:** On `V3_M1 B50`, `ep5 - ep1` CLIP proxy rises **`+19.3 pp`** `[+13.3, +25.6]` (`13.7% -> 33.0%`), yet Joint (`STABLE & CLIP`) stays tiny at **`1.9%`** (`ep1`) vs **`4.4%`** (`ep5`, diff `+2.6 pp` `[-0.4, +5.6]`).

### Q4. Fallback Physics-vs-Semantic Trade-Off (`BC-002B`, `BC-002_stop`, `BC-003`)

![EVAL-1 Physics vs Semantic Quadrants](fig3_phys_vs_clip_quadrants.png)

- **`BC-002B` (`175` paired prompts):**
  - `Prefix`: **`72.6%` (`127/175`)** `STABLE`, `27.4%` (`48`) `UNSTABLE`, `0` `INDET`; CLIP `9.7%` (`17`); **Joint `5.1%` (`9`)**.
  - `Full` (after unchecked fallback): **`1.1%` (`2/175`)** `STABLE`, `6.3%` (`11`) `UNSTABLE`, **`92.6%` (`162`) `INDETERMINATE`** (precheck); CLIP `20.0%` (`35`); **Joint `0.6%` (`1`)**.
  - Paired transitions (`Prefix -> Full`): `118/127` `STABLE` prefixes become **`INDETERMINATE`** (`7` become `UNSTABLE`, only `2` stay `STABLE`); `44/48` `UNSTABLE` prefixes become **`INDETERMINATE`**. Of the `35` Full `CLIP_OK` wins, **`33` are precheck-`INDETERMINATE`**, `1` is `UNSTABLE`, and only **`1` (`0.6%`)** is `STABLE & CLIP_OK`.
  - Split by generation rule: `B50_sup` (`n=125`) Prefix is `118/125` (`94.4%`) `STABLE`, Full is `2/125` (`1.6%`); `B50_nosup` (`n=50`) Prefix is `9/50` (`18.0%`) `STABLE` (`41` `UNSTABLE`), Full is `0/50` `STABLE` (`47` `INDET`, `3` `UNSTABLE`).
  - `BC-002_stop` (`175` non-empty pre-illegal prefixes) matches `Prefix` totals (`127/175` `STABLE`, `48` `UNSTABLE`).
- **`BC-003` (`20` pairs, strict blinding preserved):** `P01..P09` (`9` decoded) have `9/9` Prefix `STABLE` and `1/9` Full `STABLE` + `8/9` Full `INDETERMINATE`; all `4/4` human-preferred Full winners are precheck-`INDETERMINATE`. `P10..P20` (`11` pairs) remain **`BLIND_UNDECODED`** (`2/11` Prefix `STABLE`, `9/11` `UNSTABLE`; `11/11` Full `INDET`).

### Q5. `SR-001` Item-by-Item Reconciliation (`34` Structures)
Across `SR001_demo` (`13`), `SR001_ref20` (`20`), and `SR001_case1` (`1`), **14 items** (`3` `demo_r5` + `1` `demo_P02_r100` + `9` `ref20` by `p_official_equiv` / `7` by direct `official_sa` + `1` `case1`) flip from `UNSTABLE` to `STABLE` under `P-frozen`:

| Source | Item / Key | Label | Bricks | `Conn` | `P-official` Direct (`max_score`) | `P-frozen` (`max_score`) | `max_abs_residual` |
|---|---|---|---:|---:|---|---|---:|
| `SR001_demo` | `demo_ex_chair-2` | chair | 76 | 1 | `UNSTABLE` (`1.0`) | **`STABLE` (`0.3900`)** | `3.81e-09` |
| `SR001_demo` | `demo_P02` (`&_r100`) | vessel | 89 | 1 | `UNSTABLE` (`1.0`) | **`STABLE` (`0.0027`)** | `6.44e-11` |
| `SR001_demo` | `demo_P09` | bus | 83 | 1 | `UNSTABLE` (`1.0`) | **`STABLE` (`0.0020`)** | `6.38e-15` |
| `SR001_ref20` | `7` direct flips (`car×3, tower×2, jar×2`) | — | 69–177 | 1 | `UNSTABLE` (`1.0`) | **`STABLE` (`0.0000–0.0054`)** | `1.17e-17 – 2.66e-10` |
| `SR001_ref20` | `2` solver-path diffs (`424b2b9f`, `d903ff59`) | tower/jar | 292/236 | 1 | `STABLE` (`0.0041`, `0.0078`) | **`STABLE` (`0.0041`, `0.0078`)** | `2.86e-15`, `4.29e-15` |
| `SR001_case1` | `8b7893bb-8b2e-47d3-addf-1c11f7887cb5` | table | 122 | 1 | `UNSTABLE` (`1.0`) | **`STABLE` (`0.1023`)** | `6.89e-15` |

Only `3/13` `SR001_demo` outputs (`demo_ex_car` `0.0212` res, `demo_ex_sofa` `0.0317` res, `demo_P03` `0.0317` res) remain genuinely `UNSTABLE` — all three contain unsupported floating bricks (`4`, `14`, `8` bricks with no support below).

---

## 5. Bad-Case & Divergence Visual Atlas

Representative existing frozen renders (23 cases indexed in [bad_case_atlas/atlas_cases.tsv](bad_case_atlas/atlas_cases.tsv); zero new 3D renders created) illustrate all four `P-frozen × CLIP` quadrants plus `SR-001` flips:

![EVAL-1 Bad Case Atlas](bad_case_atlas/atlas_montage_quadrants.png)

---

## 6. Independent Verification & Reproducibility

Independent check script [verify_eval1.py](verify_eval1.py) verifies exact row counts (`3,940` obs, `3,289` structs, `1,214` raw `OPTIMAL` solves), strict three-state mapping invariants, `BC-003` `P10..P20` blinding (`0` decoded), `historical_metric_comparison.tsv` totals, and clean-room unhooked `patched_sa` vs `official_sa` solves across boundary flips and SR-001 structures.

### Key Deliverables (`results/v3/eval1_historical_reevaluation/`)
- Pipeline scripts: [s1_build_inventory.py](s1_build_inventory.py), [s2_reevaluate.py](s2_reevaluate.py), [s3_reconcile_and_analyze.py](s3_reconcile_and_analyze.py), [s4_figures.py](s4_figures.py), [verify_eval1.py](verify_eval1.py)
- Data tables: [inventory.tsv](inventory.tsv), [inventory_summary.json](inventory_summary.json), [unique_structures.jsonl](unique_structures.jsonl), [reevaluation_raw.jsonl](reevaluation_raw.jsonl), [per_structure_results.tsv](per_structure_results.tsv), [per_observation_results.tsv](per_observation_results.tsv), [historical_metric_comparison.tsv](historical_metric_comparison.tsv), [analysis_summary.json](analysis_summary.json)
- Atlas & reports: [bad_case_atlas/atlas_cases.tsv](bad_case_atlas/atlas_cases.tsv), [bad_case_atlas/atlas_montage_quadrants.png](bad_case_atlas/atlas_montage_quadrants.png), [fig1_metric_reconciliation.png](fig1_metric_reconciliation.png), [fig2_r2_budget_ckpt_effects.png](fig2_r2_budget_ckpt_effects.png), [fig3_phys_vs_clip_quadrants.png](fig3_phys_vs_clip_quadrants.png), [conclusion_reconciliation.md](conclusion_reconciliation.md), [missing_data.md](missing_data.md), [RUN_LOG.md](RUN_LOG.md)
