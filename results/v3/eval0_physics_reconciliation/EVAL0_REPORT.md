# EVAL-0 Closeout Report: Physical Evaluator Reconciliation

**Work Order:** EVAL-0 Closeout | Physics Evaluator Reconciliation (CPU-only, zero GPU, zero training, zero generation)
**Date:** 2026-12-01
**Prior Draft Archived:** `results/v3/eval0_physics_reconciliation/history_n58/` (n=58 provisional snapshot)
**Protocol Status:** **FROZEN** (`FROZEN_PROTOCOL.md`) — all 6 acceptance criteria satisfied on 200/200 reference structures and 16/16 fixtures.

---

## 0. Executive Summary (Evidence-Classified)

### Confirmed Facts
1. **200/200 Reference Structure Audit Complete (`reference_200_raw.jsonl`, `reference_200_results.tsv`, `evaluator_agreement.json`)**:
   - Deterministic stratified sample of 200 structures from the 4,785-structure test split (`manifest exact match: True`, 0 collisions, 0 floating bricks, 200/200 connected, 0 byte-roundtrip failures).
   - **400/400** Gurobi (`14.0.0`) solves terminated with status **`OPTIMAL`** (`200` official + `200` patched).
   - **Agreement (`official` vs `patched`):** **`72.5%` (`145/200`)**.
   - **Disagreement directionality:** **55/55 (`100%`)** disagreements are `official=UNSTABLE / patched=STABLE`; **`0`** reverse disagreements (`official=STABLE / patched=UNSTABLE`). `patched` classifies **200/200 (`100.0%`)** as `STABLE`; `official` classifies **145/200 (`72.5%`)** as `STABLE` and **55/200 (`27.5%`)** as `UNSTABLE`.
2. **Exact Cause of All 55 Disagreements (`discrepancy_atlas/disagreements_detailed.json`, `.tsv`, `tolerance_sweep.json`)**:
   - Both implementations build the exact same MIP model and obtain the same Gurobi `OPTIMAL` solutions (`official` and `patched` `max_abs_residual` match across all 55 cases).
   - Vendor (`stability_analysis.py:502-507`) tests `abs_residual > 0` (zero tolerance). Gurobi (`14.0.0`) defaults (`FeasibilityTol=1e-6`, `OptimalityTol=1e-6`, `IntFeasTol=1e-5`, `MIPGap=1e-4`, `MIPGapAbs=1e-10`, `BarConvTol=1e-8`) permit solver residues below `FeasibilityTol=1e-6`.
   - Across all 55 disagreements:
     - `max_abs_residual` (`force_abs_sum_*` / `torque_abs_sum_*`) ranges from **`1.168e-17` to `2.000e-08`** (median **`5.671e-15`**).
     - `max_signed_abs_residual` (`|force_sum_*|` / `|torque_sum_*|`) ranges from **`1.168e-17` to `6.206e-07`** (median **`2.374e-10`**), strictly `< FeasibilityTol = 1e-6`.
     - `eq_obj` ranges from **`1.446e-16` to `6.280e-06`** (median **`1.288e-13`**).
     - `min_c = min(T_ - f_down)` is strictly positive in all 55 cases (**`0.6538` to `0.9800` N**, max friction utilization `33.3%`).
   - Residual threshold sweep across all 55 disagreements: **49** flip to `STABLE` at `1e-12`, **2** at `1e-10`, **1** at `1e-9`, **2** at `1e-8`, **1** at `1e-7` (`idx=141` table, `max_abs_residual=2.000e-08`), and **0** require `> 1e-7`. All **55/55** are `STABLE` at `tol=1e-6`.
   - Direct solver replication with `patched(tol=0.0)` on the 15 smallest disagreements reproduced `official=UNSTABLE` in **15/15 (`100%`)** cases.
3. **`stability_analysis.py:472-474` `np.ones()` Fallback (`three_state_verification.json`)**:
   - Returns `np.ones(world_dim)` whenever `model.Status != OPTIMAL`, conflating `INFEASIBLE` (3), `INF_OR_UNBD` (4), `UNBOUNDED` (5), `ITERATION_LIMIT` (7), `TIME_LIMIT` (9), `NUMERIC` (12), etc.
   - Confirmed via real `IterationLimit=1` trigger on `F07`: vendor returns `np.ones(20,20,20)`, and `BrickGPT._remove_all_bricks_after_first_unstable_brick` (`vendor/BrickGPT/src/brickgpt/models/brickgpt.py:365-375`) matches `scores[brick.slice] >= 1` at brick index `0`, wiping all 30 bricks (`bricks[:0]`) and burning one `max_regenerations` attempt.
   - `brickexp/stability_patched.py:497-498` raises `RuntimeError(f"Gurobi status {model.Status}")` for all non-OPTIMAL states (the `np.ones` on line 499 is unreachable dead code).
4. **Fixture Reconciliation (`fixture_results.tsv`, `fixture_results_reconciled.tsv`, `.json`)**:
   - **16/16** fixtures verified. Under `P-frozen` (with pre-solve geometry validation): **10/10** invariant/degenerate fixtures match exact expectations, and **6/6** discriminant probes characterize the physical model as stud-tension-permitting (`glue_allowed` on `F05, F06, F07, F10, F16`) while still rejecting zero-below-contact spans (`F09 = UNSTABLE`).
   - Distinguishing legacy vs patched vs `P-frozen`:
     - `F13_empty`: `BrickStructure([]).is_stable()` returns **`STABLE`** (empty grid `np.zeros`), whereas `P-frozen` rejects empty input pre-solve as **`INDETERMINATE`**.
     - `F14_overlapping_pair`: calling `official_sa.stability_score` or `patched_sa.stability_score` directly without pre-solve collision checks returns **`STABLE`** (`OPTIMAL`); `BrickStructure.is_stable()` returns `UNSTABLE`; `P-frozen` rejects overlapping input pre-solve as **`INDETERMINATE`**.
5. **Non-Comparable Historical Artifacts (Confirmed)**:
   - Dataset `stability_scores` field (`t0_decode_scores_field.py`): empty voxels are non-zero (`0.88–1.0`, ~7900/8000 voxels = `1.0`), contradicting the published `heatmap_color = np.zeros(...)` logic.
   - Official Gradio demo (`vendor/BrickGPT/src/demo/app.py:242-254`): does not return stability verdicts or regeneration counts in responses.

### Strong Evidence
- `tol = 1e-6` is numerically and physically justified: it equals Gurobi's `FeasibilityTol=1e-6`, cleanly clears all observed MIP floating-point residues (`<= 2.000e-08`, 50× safety margin), and is >4,000× smaller than the lightest brick weight (`0.004214 N` for 1×1) and ~10⁶× smaller than friction capacity (`T_=0.98 N`).
- Note correction to prior n=58 draft (`history_n58/EVAL0_REPORT.md`): the n=58 report informally described residuals as "~1e-9" and fixture residuals as "exact 0"; direct inspection of all 55 disagreements proves `abs_` residues span `1.17e-17` to `2.00e-08` (mostly `1e-16`–`1e-14`, with 6 cases in `1e-11`–`2e-8`) while signed force/torque sums reach `6.21e-07` inside Gurobi's `FeasibilityTol=1e-6`.

### Hypotheses
- The historical SR-001 finding of "7/20 reference structures unstable locally" was caused by the same `> 0` predicate hitting solver floating-point residues rather than a physical definition mismatch. (Strongly supported by the 100% one-directional disagreement structure on 200 reference structures, though those specific 20 SR-001 structures were not re-logged in this audit.)

### Unknowns
- How the dataset's precomputed `stability_scores` column was originally generated (`0.88–1.0` with no zeros).
- What exact internal solver version/tolerances the hosted online BrickGPT demo uses (unexposed in API responses).
- Whether historical generated outputs (`BC-001/002/003`, `M1/M2`, `SR-001` demo outputs) shift substantially under `P-frozen` (requires **EVAL-1**, explicitly out of scope here).

### Incomplete Work (Scope Boundary)
- None within EVAL-0. All EVAL-0 closeout phases (1–5) are complete. **EVAL-1** and **MECH-1** have **not** been started and await Research Lead authorization.

---

## 1. Exact Physical Definition & Decision Rules

From `vendor/BrickGPT/src/brickgpt/stability_analysis/stability_analysis.py` (524 lines) and `brickexp/stability_patched.py` (549 lines):

1. **Physical Formulation (identical between `official` and `patched` default `lp=False`)**:
   - Rigid bricks with mass from `brick_library.json` (`1×1 = 0.00043 kg` to `2×6 = 0.00323 kg`), `g = 9.8`, weight `brick_weight = mass * g` acting at `(brick_x + (h-1)/2, brick_y + (w-1)/2)`.
   - Stud contacts between vertically adjacent bricks (3 contact points per stud for `min(h,w) >= 2`, 4 contact points for `min(h,w) == 1`), plus lateral same-layer face contacts (`external_x/y_pos/neg`, moment arm `brick_unit_height / 2 = 0.0048 m`), plus implicit ground support at `z = 0`.
   - Complementarity constraint per stud contact point: `n_down * f_up == 0` / `n_up * f_down == 0`, with no upper bound on `f_down`/`f_up`/`n_down`/`n_up` (tension/adhesion between contacting studs is permitted; zero below-stud contact cannot be compensated by lateral friction alone, e.g. `F09`).
   - Five soft equilibrium equations per brick (`Fx, Fy, Fz, T1, T2`) with `abs_` variables (`force_abs_sum_x/y/z`, `torque_abs_sum_1/2`) summed into `eq_obj`.
   - Objective: `min eq_obj + alpha * sum_brick_max_f_down + beta * sum_f_up` (`alpha=0.001`, `beta=1e-6`).
   - Friction capacity `T_ = (T / 1000) * g = (100 / 1000) * 9.8 = 0.98 N` enters only post-solve scoring via `min_c = min_{stud_pts}(T_ - f_down)`.

2. **Exact Decision Predicates (at `Status == OPTIMAL`)**:
   - **Legacy Vendor (`stability_analysis.py:502-507`)**:
     Brick `b` receives score `1.0` (`UNSTABLE`) iff:
     `(|Fx|_abs > 0) or (|Fy|_abs > 0) or (|Fz|_abs > 0) or (|T1|_abs > 0) or (|T2|_abs > 0) or (min_c <= 0)`
     Otherwise `score = 1 - min_c / T_`. Structure is `STABLE` iff `scores.max() < 1`.
   - **Patched Numerical (`brickexp/stability_patched.py:527-532`)**:
     Same predicate with `> tol` (`tol = 1e-6`) instead of `> 0`.
   - **Frozen Protocol (`P-frozen`, `FROZEN_PROTOCOL.md`)**:
     Mandatory pre-solve parse & geometry checks (empty, format, library size, out-of-bounds, collision → `INDETERMINATE`) + patched MIP (`tol = 1e-6`, `grb_params = {}`, `time_limit = None`) + explicit three-state status mapping.

---

## 2. Three-State Protocol & Solver Status Audit (Phase 4)

Verified in `results/v3/eval0_physics_reconciliation/three_state_verification.json` (`t6_verify_three_state.py`):

| Solver / Input Condition | Vendor `stability_analysis.py` | `brickexp/stability_patched.py` | `brickexp/checker.py` | `P-frozen` Protocol |
|---|---|---|---|---|
| Empty input (`F13`) | `BrickStructure([])` → `np.zeros` → **`STABLE`** | `0` bricks → **`STABLE`** (without precheck) | `failure='format'` | **`INDETERMINATE`** (pre-solve) |
| Invalid geometry / collision (`F14`) | Direct `stability_score` → **`STABLE`** (`BrickStructure.is_stable()` → `UNSTABLE`) | Direct `stability_score` → **`STABLE`** (without precheck) | `failure='collision'` | **`INDETERMINATE`** (pre-solve) |
| `OPTIMAL` (2) | Evaluate `> 0` & `min_c <= 0` | Evaluate `> tol` & `min_c <= 0` | Evaluates (`NumericFocus=3, time_limit=120`) | Evaluate `> 1e-6` & `min_c <= 0` |
| `INFEASIBLE` (3) | Returns `np.ones` (`UNSTABLE` + brick-0 wipe) | Raises `RuntimeError('Gurobi status 3')` | `failure='checker_error'` | **`UNSTABLE`** (`certified_infeasible`) |
| `INF_OR_UNBD` (4) | Returns `np.ones` | Raises `RuntimeError('Gurobi status 4')` | `failure='checker_error'` | **`INDETERMINATE`** unless `DualReductions=0` resolves to `INFEASIBLE` |
| `UNBOUNDED` (5) | Returns `np.ones` | Raises `RuntimeError('Gurobi status 5')` | `failure='checker_error'` | **`INDETERMINATE`** + `formulation_defect` flag (never `STABLE`) |
| `ITERATION_LIMIT` (7) | Returns `np.ones` (real trigger on F07 wiped 30/30 bricks) | Raises `RuntimeError('Gurobi status 7')` | `failure='checker_error'` | **`INDETERMINATE`** |
| `TIME_LIMIT` (9) | Returns `np.ones` | Raises `RuntimeError('Gurobi status 9')` | `failure='checker_error'` | **`INDETERMINATE`** |
| `INTERRUPTED` (11), `NUMERIC` (12), `SUBOPTIMAL` (13) | Returns `np.ones` | Raises `RuntimeError` | `failure='checker_error'` | **`INDETERMINATE`** |

Code-level audit gaps recorded in `three_state_verification.json` (historical files preserved unmodified):
- `eval0_lib.py:109` (`run_official`) maps statuses not in `(7,9,11,12)` (such as `5 UNBOUNDED`, `13 SUBOPTIMAL`) to `UNSTABLE`, and `eval0_lib.py:140` (`run_patched`) maps all exceptions (including `3 INFEASIBLE`) to `INDETERMINATE`. Neither performs pre-solve collision checks.
- `t1_fixtures.py` omits `official_tol0` on `F13_empty` (causing `DISAGREE` in `fixture_results.tsv`) and does not precheck collisions on `F14_overlapping_pair` (`invariant_FAIL` in `fixture_results.tsv`). Reconciled table saved separately in `fixture_results_reconciled.tsv`.

---

## 3. 200-Reference-Structure Reconciliation (Phase 2 & Phase 5)

### 3.1 Overall Agreement & Legality (`evaluator_agreement.json`)

| Metric | Value (`n = 200`) |
|---|---|
| `official` vs `patched` agreement | **72.5% (145/200)** |
| `official=STABLE \| patched=STABLE` | **145 (72.5%)** |
| `official=UNSTABLE \| patched=STABLE` | **55 (27.5%)** |
| `official=STABLE \| patched=UNSTABLE` | **0 (0.0%)** |
| `official` `STABLE` / `UNSTABLE` | 145 / 55 |
| `patched` `STABLE` / `UNSTABLE` | **200 / 0** |
| Solver status (`official` + `patched`) | **400/400 `OPTIMAL`** |
| Input legality (collisions / floating / roundtrip fail / connected) | 0 / 0 / 0 / 200 |

### 3.2 Breakdown by Brick Count, Height, and Category (`evaluator_agreement.json`)

| Brick Bucket | n | `official` STABLE | `patched` STABLE | Disagreements | Agreement |
|---|---|---|---|---|---|
| 0–50 | 21 | 16 | 21 | 5 | 76.2% |
| 50–100 | 89 | 61 | 89 | 28 | 68.5% |
| 100–150 | 43 | 32 | 43 | 11 | 74.4% |
| 150–200 | 18 | 15 | 18 | 3 | 83.3% |
| 200–300 | 18 | 14 | 18 | 4 | 77.8% |
| 300–500 | 11 | 7 | 11 | 4 | 63.6% |

| Height Bucket | n | `official` STABLE | `patched` STABLE | Disagreements | Agreement |
|---|---|---|---|---|---|
| 1–4 | 3 | 3 | 3 | 0 | 100.0% |
| 4–8 | 68 | 44 | 68 | 24 | 64.7% |
| 8–12 | 40 | 31 | 40 | 9 | 77.5% |
| 12–19 | 89 | 67 | 89 | 22 | 75.3% |

Category disagreement counts (`evaluator_agreement.json`): `sofa` 10/21, `car` 6/23, `vessel` 5/9, `chair` 4/35, `table` 4/44, `bookshelf` 3/4, `bottle` 3/4, `tower` 3/4, `train` 3/4, `basket` 2/4, `bowl` 2/4, `bus` 2/4, `pot` 2/4, `bed` 1/4, `birdhouse` 1/4, `jar` 1/4, `mug` 1/4, `piano` 1/4, `bench` 1/8, `camera` 0/4, `guitar` 0/4. (Per-category sample sizes `n=4` for minor classes are too small for category-level inference.)

---

## 4. Detailed Disagreement Diagnostics (Phase 3)

Saved in `discrepancy_atlas/disagreements_detailed.json`, `discrepancy_atlas/disagreements_detailed.tsv`, and `tolerance_sweep.json`:

- **Solver tolerances queried from Gurobi `14.0.0` (`Model.Params`)**: `FeasibilityTol=1e-6`, `OptimalityTol=1e-6`, `IntFeasTol=1e-5`, `MIPGap=1e-4`, `MIPGapAbs=1e-10`, `BarConvTol=1e-8`, `NumericFocus=0`, `MIPFocus=1`, `IterationLimit=1e6`, `ScaleFlag=-1`.
- **Residual magnitude distribution (`n=55`)**:
  - `abs_` variable max residual: `[1.168e-17, 2.000e-08]`, median `5.671e-15`.
  - Signed balance max residual (`|force_sum_*|` / `|torque_sum_*|`): `[1.168e-17, 6.206e-07]`, median `2.374e-10`.
  - Why `abs_` can be `1e-15` while `signed` is `1e-9`–`1e-7`: `force_abs_sum == gp.abs_(force_sum)` is a general constraint satisfied up to Gurobi's `FeasibilityTol = 1e-6`.
  - Largest 5 cases by `max_abs_residual`:
    1. `idx=141` (`table`, `05d183ea...`, `n=141`): `max_abs_res = 2.000e-08`, `max_signed = 4.194e-07`, `eq_obj = 6.280e-06`, `min_c = 0.8536`, flips at `1e-7`.
    2. `idx=103` (`jar`, `2c95aae1...`, `n=166`): `max_abs_res = 6.190e-09`, `max_signed = 6.206e-07`, `eq_obj = 1.160e-06`, `min_c = 0.8323`, flips at `1e-8`.
    3. `idx=76` (`chair`, `5e8559d6...`, `n=140`): `max_abs_res = 3.400e-09`, `max_signed = 6.203e-07`, `eq_obj = 1.286e-06`, `min_c = 0.6538`, flips at `1e-8`.
    4. `idx=116` (`pot`, `7ed0577c...`, `n=329`): `max_abs_res = 1.126e-10`, `max_signed = 1.126e-10`, `eq_obj = 1.405e-09`, `min_c = 0.9749`, flips at `1e-9`.
    5. `idx=29` & `idx=32` (`bowl`, `29310d0d...` / `ccae7fcd...`, `n=382`): `max_abs_res = 6.730e-11`, `max_signed = 6.730e-11`, `eq_obj = 1.371e-09`, `min_c = 0.9747`, flips at `1e-10`.
- **Conclusion**: All 55 disagreements are 100% explained by vendor's strict `> 0` residual test flagging Gurobi solver residues that lie strictly inside Gurobi's `FeasibilityTol=1e-6`.

---

## 5. Acceptance Criteria & Protocol Freeze Decision

| # | Criterion | Status | Evidence |
|---|---|---|---|
| 1 | 200/200 reference structures accounted for | **PASS** | `reference_200_raw.jsonl` (200/200, manifest match True, 400/400 `OPTIMAL`) |
| 2 | 16/16 fixtures verified | **PASS** | `fixture_results.tsv` + `fixture_results_reconciled.tsv` (10/10 invariants ok, 6/6 probes characterized) |
| 3 | Original & new disagreements explained | **PASS** | `disagreements_detailed.json` (55/55 diagnosed, 100% one-directional, `max_abs_res <= 2.000e-08`, 15/15 `tol=0` replicates) |
| 4 | Solver failures never silently classified as STABLE | **PASS** | `three_state_verification.json` (real `ITERATION_LIMIT`/`TIME_LIMIT`, 9 status codes, 7 invalid-geometry prechecks) |
| 5 | Numerical tolerance justified | **PASS** | `tol=1e-6` matches `FeasibilityTol=1e-6`, >50× max residue `2.000e-08`, <1/4000 min brick weight |
| 6 | All calculations reproducible | **PASS** | Deterministic scripts & commands in §6 |

**Verdict:** `FROZEN_PROTOCOL.md` is promoted from `PROVISIONAL` to **`FROZEN`**.

---

## 6. Remaining Limitations & Next Step Recommendation

### Limitations
- **Adhesion/glue assumption is intrinsic to BrickGPT's MIP**: The model allows stud tension and balances off-center cantilevers (`F05, F10, F16`) without rigid-body tipping rejection. `P-frozen` faithfully standardizes this official physical model; changing it would be a different physics definition.
- **No `INFEASIBLE` structure occurred naturally in the 200 reference structures** (because equilibrium constraints are soft and contact forces are unbounded), so `INFEASIBLE` handling is verified via status injection while `ITERATION_LIMIT`/`TIME_LIMIT` are verified via real Gurobi triggers.
- **`brickexp/checker.py` defaults**: uses `NumericFocus=3` and `time_limit=120` rather than `FROZEN_PROTOCOL.md`'s default `{}` and `None`. Any experiment using `checker.py` must document those overrides.

### Reproduction Commands (from repo root)
```powershell
D:\miniconda\python.exe results/v3/eval0_physics_reconciliation/t1_fixtures.py
D:\miniconda\python.exe results/v3/eval0_physics_reconciliation/t1b_fixtures_reconciled.py
D:\miniconda\python.exe -u results/v3/eval0_physics_reconciliation/t2b_reference200_par.py
D:\miniconda\python.exe results/v3/eval0_physics_reconciliation/t3_aggregate.py
D:\miniconda\python.exe -u results/v3/eval0_physics_reconciliation/t5_disagreement_diagnostics.py
D:\miniconda\python.exe results/v3/eval0_physics_reconciliation/t6_verify_three_state.py
```

**Next Step (awaiting Research Lead authorization; NOT started):** Proceed to **EVAL-1** (offline recalibration of historical saved outputs under `P-frozen`) before any new generation (**MECH-1**).
