# EVAL-1 Run Log

- **Environment:** Windows CPU-only (`18` logical cores), `D:\miniconda\python.exe`, Gurobi `14.0.0` WLS academic license (`[redacted]`).
- **Frozen Authority:** `results/v3/eval0_physics_reconciliation/FROZEN_PROTOCOL.md` (`STATUS: FROZEN`, `tol=1e-6`, `lp=False`, `grb_params={}`, `time_limit=None`).

## Execution Timeline
1. **`s1_build_inventory.py`**:
   - Command: `D:\miniconda\python.exe -u results/v3/eval1_historical_reevaluation/s1_build_inventory.py` -> exit `0`.
   - Built `inventory.tsv` (**3,940** observations: **1,139** `Tier1_Mandatory`, **2,801** `Tier2_Additional`; **1,669** `valid_geom`, **2,271** precheck-invalid), `unique_structures.jsonl` (**1,214** unique valid geometries + **2,075** unique precheck-invalid hashes), `inventory_summary.json`, `missing_data.md`.
2. **`s2_reevaluate.py` (Tier 1 Mandatory — 423 unique valid structures)**:
   - Initial run (`--tier Tier1_Mandatory --workers 6`, default Gurobi threads) reached 214 solved records before being paused to eliminate `6×18` thread oversubscription (`11.89s` at `threads=1` vs `154.0s` thrashed on `U_963c8d2b65c5d325`).
   - Resumed `--tier Tier1_Mandatory --workers 10 --threads 1` (`209` remaining, elapsed `1333.0s`) -> exit `0`, **423/423** `OPTIMAL`.
3. **`s2_reevaluate.py` (Tier 2 Additional — 791 remaining unique valid structures)**:
   - Run via `--tier ALL --workers 10 --threads 1` across two resumable batches (repaired `0` bad lines after server restarts; final `187` structures elapsed `1508.0s`) -> exit `0`.
   - Exported `per_structure_results.tsv` (**3,289** rows), `per_observation_results.tsv` (**3,940** rows, `unsolved=0`).
   - Result: **1,214/1,214** unique valid geometries `OPTIMAL` (`Status == 2`), `0` non-OPTIMAL solver failures; `152/1,214` one-directional `P-official = UNSTABLE -> P-frozen = STABLE` flips (`max_abs_residual` `1.499e-18` to `2.606e-07`).
4. **`s3_reconcile_and_analyze.py`**:
   - Command: `D:\miniconda\python.exe -u results/v3/eval1_historical_reevaluation/s3_reconcile_and_analyze.py` -> exit `0`.
   - Wrote `historical_metric_comparison.tsv` (31 rows), `analysis_summary.json`, and copied `23` existing PNGs into `bad_case_atlas/`.
5. **`s4_figures.py`**:
   - Command: `D:\miniconda\python.exe -u results/v3/eval1_historical_reevaluation/s4_figures.py` -> exit `0`.
   - Generated `fig1_metric_reconciliation.png`, `fig2_r2_budget_ckpt_effects.png`, `fig3_phys_vs_clip_quadrants.png`, and `bad_case_atlas/atlas_montage_quadrants.png`.
6. **`verify_eval1.py`**:
   - Command: `D:\miniconda\python.exe -u results/v3/eval1_historical_reevaluation/verify_eval1.py` -> exit `0`.
   - Passed all table invariants (`3,940` obs, `3,289` unique structs, `1,214` raw `OPTIMAL` solves), strict 3-state assertions, `BC-003` `P10..P20` blinding (`BLIND_UNDECODED`), comparison table totals, and `21` clean-room unhooked solves (including `10` boundary flips, `SR001_case1`, `4` `SR001_demo`, and `6` stratified samples).
