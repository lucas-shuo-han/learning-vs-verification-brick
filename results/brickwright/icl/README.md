# In-context combination

[Reproduce Figure 8 and Table 5](../README.md) · [20 pairs and renders](output/icl-combine-model/ICL_COMBINE_VISUAL_REVIEW.md) · [Results by task](results_master.csv)

The two conditions use the same targets and tools. Only the two-shot prompt includes the source captions, Python programs and an instruction to adapt them. The images in Figure 8 illustrate the task and the two-shot result. The agent received the source programs and captions without those example images.

- [Pair definitions](output/icl-combine-model/pairs.json) and [40 source examples](output/icl-combine-model/examples/) identify the inputs.
- [Attempt index](generation_attempts.csv) includes five superseded infrastructure attempts. [Run records](output/icl-combine-model/runs/) include receipts, metadata and selected requests.
- The [data dictionary](DATA_DICTIONARY.md) explains the denominators and visual scores. See the [runtime notes](REPRODUCE.md) for offline checks and the original setup.
- Historical notes in Chinese cover the [experiment](EXPERIMENT_1.md), [metrics](PAPER_NOTES.md), [visual evaluation](output/icl-combine-model/evaluation/METHOD.md) and [additional results](output/icl-combine-model/evaluation/RESULTS.md).

The source builds come from [BrickBench-Runs](https://huggingface.co/datasets/kulits/BrickBench-Runs/tree/feecb33e7f2aa9d35e6e894c7333d44602c12ca0). See [BrickWright](https://github.com/AvaLovelace1/brickwright), [source revision](provenance/source_revision.txt), [license](brickwright/LICENSE) and [asset attribution](brickwright/packages/bricklayer/NOTICE).
