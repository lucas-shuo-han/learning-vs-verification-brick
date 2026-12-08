# FROZEN_PROTOCOL — Physical Evaluation Protocol (`P-frozen`)

**STATUS: FROZEN (2026-12-01)**

Both activation conditions from the provisional draft (`history_n58/FROZEN_PROTOCOL.md`) and all six closeout acceptance criteria have been verified:
1. `t2b_reference200_par.py` completed **200/200** deterministic stratified reference structures in `reference_200_raw.jsonl` (exact manifest match: `200/200`, `400/400` Gurobi solves `OPTIMAL`).
2. Official-vs-patched agreement remained strictly **one-directional** (`145` both `STABLE`, `55` `official=UNSTABLE / patched=STABLE`, **`0`** reverse disagreements), and all `55/55` disagreements were diagnosed with `max_abs_residual <= 2.000e-08 < tol = 1e-6` (`discrepancy_atlas/disagreements_detailed.json`).

---

## 1. Primary Metric Definition (`P-frozen`)

Given a brick text `text` (reference implementation: `classify_p_frozen` in `t6_verify_three_state.py`):

```text
1. Parse: every non-empty line must match ^(\d+)x(\d+) \((\d+),(\d+),(\d+)\)$
   - Empty input                               -> INDETERMINATE(input: empty_input)
   - Any line fails full-line regex            -> INDETERMINATE(input: format_error)
   - Any (h,w) not in the 14 library sizes     -> INDETERMINATE(input: unsupported_dimensions)
2. Geometry validation (MANDATORY before Gurobi solving; prevents F14 false positives)
   - Out-of-bounds (x<0, y<0, x+h>20, y+w>20, z<0, z>=20) -> INDETERMINATE(input: out_of_bounds)
   - Collision (voxel occupied by >=2 bricks)             -> INDETERMINATE(input: collision)
3. Construct BrickStructure -> to_json() (canonical normalized geometry)
4. Solve stability MIP (exact official formulation: stud/lateral contacts, T_=0.98 N, alpha=0.001, beta=1e-6)
   - Status == OPTIMAL (2)                     -> evaluate Step 5
   - Status == INFEASIBLE (3)                  -> UNSTABLE(certified_infeasible)
   - Status == INF_OR_UNBD (4)                 -> re-solve with DualReductions=0 to disambiguate
                                                  (INFEASIBLE -> UNSTABLE; UNBOUNDED -> INDETERMINATE + flag);
                                                  if not disambiguated -> INDETERMINATE(solver)
   - Status == UNBOUNDED (5)                   -> INDETERMINATE(solver) + formulation_defect flag (never STABLE)
   - Status in {ITERATION_LIMIT (7), TIME_LIMIT (9),
                INTERRUPTED (11), NUMERIC (12),
                SUBOPTIMAL (13), other}        -> INDETERMINATE(solver) unless a valid certificate establishes otherwise
5. At OPTIMAL:
   verdict = STABLE   if scores.max() < 1
             UNSTABLE otherwise                (residual predicate > tol = 1e-6, see §2)
```

**Required return fields**: `verdict`, `reason`, `status`, `status_name`, `max_score`, `n_unstable_voxels`, `solver_seconds`, `impl`, `tol`.
**Invariant**: Under no circumstances may a non-OPTIMAL solve or invalid geometry be classified as `STABLE`.

## 2. Frozen Tolerances and Parameters

| Parameter | Value | Justification |
|---|---|---|
| `tol` (residual threshold) | **`1e-6`** | Matches Gurobi's default `FeasibilityTol=1e-6` and `OptimalityTol=1e-6`; sits 50× above the largest observed `abs_` residual (`2.000e-08`) across all 55 reference disagreements (signed residuals up to `6.206e-07`), while remaining >4,000× smaller than the lightest brick's weight (`0.004214 N` for 1×1) and ~10⁶× smaller than friction capacity (`T_=0.98 N`). |
| `world_dimension` | `(20, 20, 20)` | Task definition |
| `alpha`, `beta`, `T`, `g`, brick unit dimensions | `0.001` / `1e-6` / `100` / `9.8` / `0.0096` / `0.0078` | Official defaults (`vendor/BrickGPT`), unchanged |
| `lp` | `False` (MIP, official formulation) | Pure LP epigraph form is diagnostic-only, not the primary protocol |
| `grb_params` | `{}` (Gurobi defaults: `MIPFocus=1`, `IterationLimit=1e6`, `FeasibilityTol=1e-6`, `OptimalityTol=1e-6`, `IntFeasTol=1e-5`) | Note: `brickexp/checker.py` overrides `NumericFocus=3` and `time_limit=120`; any non-default solver parameter must be logged explicitly |
| `time_limit` | `None` (unset in primary protocol) | Setting a wall-clock timeout converts slow solves into `INDETERMINATE` and is load-sensitive |

## 3. Parallel Reporting (Three Metrics Reported Together)

Do not collapse distinct physical/numerical definitions into a single unreported number:

| Column | Definition | Role |
|---|---|---|
| `P-frozen` | §1 above (`tol=1e-6`, pre-solve geometry validation, three-state status handling) | **Primary research metric**, comparable across experiments |
| `P-official` | Legacy vendor code (`stability_analysis.py`: residual `> 0`, non-OPTIMAL returns `np.ones`) | Baseline compatibility column only (27.5% false-positive rate on reference structures due to solver float residues) |
| `connectivity` | Graph connected to `z=0` + no floating bricks + no collisions | Historical comparison appendix only; never valid as a standalone stability claim |

## 4. Mandatory Reporting Metadata

- Sample size `N`, deterministic sampling rule, and pre-solve excluded counts (`format`, `out_of_bounds`, `collision`, `empty`).
- Full three-state verdict distribution (`STABLE`, `UNSTABLE`, `INDETERMINATE`); **`INDETERMINATE` must never be merged into `STABLE` or `UNSTABLE`**.
- Gurobi `Model.Status` distribution across all solver invocations.
- When `P-official` is reported alongside `P-frozen`, report agreement rate and directional breakdown.

## 5. Known Non-Comparable / Unusable Sources

1. Dataset field `stability_scores` (in HF `stable_text2_brick`): **unusable** (empty voxels are non-zero `0.88–1.0` with ~7900/8000 voxels equal to `1.0`, contradicting the published code's `np.zeros` initialization).
2. Official online Gradio demo: **does not expose stability verdicts** in API responses (`rejection_reasons` / `n_regenerations` are server-console-only); output byte-invariance under `max_regenerations` changes is not evidence of stability.
3. Historical experiment numbers (`BC-001/002/003`, ablation tables, `SR-001` 4/10 & 13/20) computed under `connectivity` or `P-official`: **cannot be directly compared against `P-frozen` until recalibrated in EVAL-1**.

## 6. Implementation Pointers & Audit Notes

- Official vendor implementation (read-only): `vendor/BrickGPT/src/brickgpt/stability_analysis/stability_analysis.py`
- Patched solver wrapper: `brickexp/stability_patched.py` (uses `tol`, raises `RuntimeError` on non-OPTIMAL, optional LP/params; callers must enforce pre-solve geometry checks and distinguish `INFEASIBLE` from other non-OPTIMAL statuses)
- Reference three-state P-frozen classifier & status verification: `results/v3/eval0_physics_reconciliation/t6_verify_three_state.py` (`classify_p_frozen`)
- Note on `brickexp/checker.py`: enforces pre-solve `format`/`out_of_bounds`/`collision`/`floating` checks, but defaults to `grb_params={"NumericFocus": 3}`, `time_limit=120`, and maps all solver exceptions (including `INFEASIBLE`) to `failure="checker_error"`.
- Verification scripts & artifacts in `results/v3/eval0_physics_reconciliation/`:
  - Fixtures: `t1_fixtures.py`, `t1b_fixtures_reconciled.py` → `fixture_manifest.json`, `fixture_results.tsv`, `fixture_results_reconciled.tsv` / `.json`
  - 200-structure audit: `t2b_reference200_par.py` → `reference_200_raw.jsonl` → `t3_aggregate.py` → `reference_200_results.tsv`, `evaluator_agreement.json`, `solver_status_audit.json`
  - Disagreement diagnostics: `t5_disagreement_diagnostics.py` → `discrepancy_atlas/disagreements_detailed.json` / `.tsv`, `tolerance_sweep.json`
  - Three-state verification: `t6_verify_three_state.py` → `three_state_verification.json`
