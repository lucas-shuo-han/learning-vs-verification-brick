# Distillation results

| File | Unit of analysis |
|---|---|
| [Training log](training_metrics.csv) | 257 optimizer updates for Figure 9 |
| [Validation runs](paired_runs.csv) | 9 runs per model |
| [Paired comparison](paired_comparison.csv) | 9 matched object–seed pairs |
| [Held-out test](final_test.csv) | 10 objects evaluated with the final adapter |
| [Summary](summary.json) | Two validation groups and one test group |

## Table 8

Both models completed 0/9 validation runs across three objects and three seeds. Repeated actions stopped seven base runs and six fine-tuned runs. The remaining two and three runs reached the 30-turn cap. Two pairs switched from repetition to the cap and one switched in the opposite direction. Neither change demonstrates task progress.

The fine-tuned model completed 0/10 test runs. Nine stopped after [repeated actions](../examples/student_loop/README.md). In the remaining case, `sample-0102`, the model stopped with collision and connectivity errors. No test run had an infrastructure failure.

## Reading the logs

- `finalized` requires validation and export. `stop_reason` distinguishes `repeated_action`, `max_turns` and `model_stopped`.
- `repeated_rounds` may include several sequences of repeats. Use `stop_reason` to count repetition stops.
- `infrastructure_error` tracks system failures. Individual tools can still return errors.
- `source_record` identifies an original archive path relative to `harness_project`. `elapsed_seconds` includes queueing, generation and tools.
- Training loss measures prediction of the teacher completion. The log retains original group labels. Early missing learning rates and gradient norms are blank.
