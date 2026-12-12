# BrickWright agent distillation

[Reproduce Figure 9 and Tables 6–8](../README.md) · [Run records](results/README.md) · [Training log](results/training_metrics.csv)

The student learns to predict the next visible assistant action from a DeepSeek teacher's interaction history. Evaluation lets the student act on its own tool feedback. The training loss fell, but neither model completed a paired validation task.

- [Teacher data and splits](docs/DATA.md), [work list](data/works.csv) and [12-turn example](examples/teacher_basket/README.md)
- [Settings](configs/), [prompts](prompts/), [training and evaluation code](code/) and [environment](docs/REPRODUCIBILITY.md)
- [Historical experiment notes in Chinese](EXPERIMENT.md), [artifact scope](ARTIFACTS.md) and [licenses](licenses/)

Run `python scripts/verify_bundle.py` from this directory to check hashes, object-level splits, paired evaluation records and the training log.
