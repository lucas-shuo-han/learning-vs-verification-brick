# Teacher trajectories and splits

The teacher received a StableText2Brick caption from the BrickGPT snapshot `stabletext2brick_raw_v1` without target images or code. Each task ended with “Once the result matches the description, finalize it. Do not repeatedly refine minor details.” See the [system message](../prompts/system_message.json) and [tools](../prompts/tools.json).

Requests used `deepseek-v4-flash`. The [basket example](../examples/teacher_basket/README.md) returned `deepseek-flash`. Neither name identifies an immutable checkpoint. Success required validation and export. The builds received no independent human fidelity ratings.

## Table 6

| Split | Objects | Decisions |
|---|---:|---:|
| Training | 247 | 5,052 |
| Validation | 17 | 328 |
| Test | 11 | 213 |
| Total | 275 | 5,593 |

The [work list](../data/works.csv) records captions, source rows and trajectory lengths. Each decision can include multiple tool calls. Trajectories span 5–50 decisions (median 19, mean 20.34). The [summary](../data/teacher_dataset_summary.json) records 1,255 unique images and one excluded trajectory with an invalid control character.

The [split manifest](../data/split_manifest.json) assigns each object using the first eight hexadecimal digits of SHA-256 over `brickwright-sft-v1:42:` followed by its `object_id`. Convert those digits to an integer and take the remainder modulo 10,000. Values below 9,000 go to training, 9,000–9,499 to validation and the rest to test.

Length filtering selected 229 training objects (4,317 decisions) and 10 of 11 test objects. Paired validation used three objects with seeds 42, 43 and 44. These nine runs per model cover only three distinct objects. Validation informed subsequent design choices. Neither validation nor test objects contributed training updates.

## Supervision

Each prompt includes instructions, the caption, previous assistant actions, tool feedback and observed images. Loss applies only to the current visible teacher response and structured tool calls. Hidden reasoning and previous messages receive no supervision.

Training and evaluation used the Qwen tokenizer and chat template with thinking disabled. The vision backbone and merger stayed frozen. Cached features depend on the model, processor and image bytes.
