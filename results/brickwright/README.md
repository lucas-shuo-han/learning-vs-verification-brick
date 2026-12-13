# BrickWright · Appendix E

From the repository root, install the CPU dependencies and run one command.

```bash
python -m pip install -r requirements-lock.txt
python results/brickwright/reproduce.py
```

The script checks the two file manifests, validates the split and run records, and writes the following six files to `output/brickwright/`. Use `--out PATH` for another destination outside the snapshot. Once the dependencies are installed, this workflow runs offline on CPU without model weights, API keys, a solver, or a copy of the paper.

| Paper item | Output | Inputs and calculation |
|---|---|---|
| Figure 8 | figure8.pdf | The two source renders and the two-shot output for pairs 001, 002, 005, 012, 015 and 018. The script crops only the margins and assembles all 18 images from the saved PNGs. |
| Table 5 | table5.csv | [Attempt index](icl/generation_attempts.csv), [selected runs](icl/results_master.csv) and individual receipts. Count validated exports and average turns over all tasks, including runs at the cap. Only the last row excludes pilot 001. |
| Figure 9 | figure9.png | [257 updates](distillation/results/training_metrics.csv). Each orange value averages the current and up to nine preceding losses. Linear axes show changes in loss per optimizer update. One training run provides no between-run error bars. |
| Table 6 | table6.csv | [Teacher work list](distillation/data/works.csv). Count distinct objects and sum decisions by split and training selection. Caption statistics are printed separately. |
| Table 7 | table7.csv | [Training](distillation/configs/sft.json), [decoding](distillation/configs/evaluation.json) and update log. The table lists the settings as individual fields. The selection contains 4,317 decisions, of which the evaluated checkpoint processed 4,108 in 257 updates. |
| Table 8 | table8.csv | [Paired validation](distillation/results/paired_runs.csv) and [held-out test](distillation/results/final_test.csv). Count stop reasons separately by model and split. |

### E.1 · Combining two builds

Both conditions share the target, tools and 400-part limit. Two-shot adds source captions, code and an instruction to adapt them. This comparison measures the combined prompt change. The pilot allowed 200 turns and the other 19 pairs allowed 100. Five earlier infrastructure attempts remain in the index. The 40 selected runs yielded 17/20 and 20/20 exports, with 80.75 and 62.05 mean turns. Export verifies completion, not design fidelity. The six illustrations are selected examples.

[All pairs and images](icl/output/icl-combine-model/ICL_COMBINE_VISUAL_REVIEW.md) · [Experiment code](icl/brickwright/packages/brickwright/src/brickwright/experiments/) · [Data dictionary](icl/DATA_DICTIONARY.md) · [Snapshot notes](icl/README.md)

The 40 source builds include captions, code, provenance and renders from [BrickBench-Runs](https://huggingface.co/datasets/kulits/BrickBench-Runs/tree/feecb33e7f2aa9d35e6e894c7333d44602c12ca0). The upstream download logic is in `combine_prepare.py`. See the [framework license](icl/brickwright/LICENSE) and [BrickLayer notice](icl/brickwright/packages/bricklayer/NOTICE).

### E.2 · Agent distillation

The [teacher snapshot](distillation/data/teacher_dataset_summary.json) covers 275 trajectories and 5,593 decisions. The [example](distillation/examples/teacher_basket/) includes a 12-turn transcript, feedback, code and images. The [training and evaluation code](distillation/code/), [prompts](distillation/prompts/) and [configuration](distillation/configs/) document the experiment. Teacher captions come from StableText2Brick. The caption and original source row for each object are included in the work list.

Base and fine-tuned validation runs used the same three objects, three seeds per object, tools and 30-turn cap. Each model completed 0/9. Only the fine-tuned model ran on the separate ten-object test (0/10). The three counts are descriptive. The test is not a paired comparison.

### Scope

The two snapshots reproduce the reported plots and tables from saved observations. Fonts and spacing may vary across platforms. They include code and selected traces. Full request archives, SDK meshes, the full multimodal training corpus and student weights are outside this release. Historical absolute paths in metadata identify original runs and are not needed by the offline script. The original experiment drivers have additional platform and data requirements. See [ICL notes](icl/REPRODUCE.md) and [distillation notes](distillation/docs/REPRODUCIBILITY.md). The upstream licenses and notices still apply.
