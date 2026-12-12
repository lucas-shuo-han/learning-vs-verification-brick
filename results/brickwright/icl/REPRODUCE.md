# Checking the combination study

For Figure 8 and Table 5, follow the [Appendix E instructions](../README.md). For a more detailed audit, run these commands from `results/brickwright/icl/` with standard Python.

```bash
python tools/verify_bundle.py --root .
python tools/recompute_results.py --root .
```

The first command checks SHA-256 hashes. The second compares saved summaries with completion and turns for 40 runs, dependency-aware visual scores for 37 exports and preference votes for 17 pairs. Neither command calls a model or requires the original Windows paths.

## Original generation environment

The original runs used Windows, Conda environment `brick` and an RTX 4060 with 8 GB of memory. See `provenance/environment.json` and `requirements-snapshot.txt`. Batch and rendering locks use Windows `msvcrt`. Linux requires changes.

The following setup requires the separate SDK archives, which are outside this release. Use a working copy.

```bash
python tools/restore_archives.py --archive-dir ../raw_archives --kind sdk --output .
python -m pip install -r requirements-snapshot.txt
python -m pip install -e brickwright/packages/bricklayer -e brickwright/packages/brickwright
```

Follow `brickwright/setup_rendering.ps1` and the framework README to install LDraw and set `LDRAW_LIBRARY_PATH`. Supply `DS_API` through the environment for live requests. Before concurrent runs, set `OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS`, `MKL_NUM_THREADS` and `NUMEXPR_NUM_THREADS` to 1. Run framework tests from `brickwright/` after restoring the assets.

## Code map

In the [experiments directory](brickwright/packages/brickwright/src/brickwright/experiments/), `combine_data.py` defines the pairs and targets. `combine_prepare.py` prepares and validates examples. `combine_runtime.py` initializes the prompt and enforces the 400-part limit and inspection checks.

`combine_runner.py` and `combine_retry.py` handle generation and infrastructure recovery. Model failures and turn limits remain in the results. `combine_archive.py` records trajectories, images and code. `combine_eval_render.py` renders the builds. `combine_eval_core.py` and `combine_evaluate.py` implement visual questions and anonymous comparisons. `combine_progress_report.py` produces progress reports.

Check root and output paths before running the drivers. Existing receipts can cause tasks to be skipped. Use a fresh output directory. The code reflects the working tree at packaging time. Hosted model aliases can change, and DeepSeek thinking mode ignores temperature. New generations may differ.
