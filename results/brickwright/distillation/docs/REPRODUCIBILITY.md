# Distillation workflow

Follow the [offline instructions](../../README.md) for Figure 9 and Tables 6–8. From `results/brickwright/distillation/`, run `python scripts/verify_bundle.py` to check hashes, local links, splits, evaluation counts and the update log.

## Original environment

The Windows client ran BrickWright tools and sent rendered images to a Linux server with one NVIDIA A800 80 GB GPU for inference. Training ran on the same server. Timings include communication and local tool execution.

The environment used PyTorch 2.7.0+cu118, Transformers 5.21.0, PEFT 0.21.0, Accelerate 1.15.0, safetensors 0.8.0 and flash-linear-attention 0.6.0. Install a compatible PyTorch build separately from the [requirements](../code/remote_project/requirements-qwen35.txt). Optional `causal-conv1d` wheels must match Python, CUDA and PyTorch.

The [code snapshot](../provenance/copied_sources.json) retains machine-specific paths. A live rerun requires the original sibling directories `brickwright/`, `brickwright-brickgpt/` and `remote_project/` or equivalent path changes, plus BrickLayer, LDraw, the original generator sources, frozen data, base weights and adapter. See the [artifact scope](../ARTIFACTS.md) and [framework hashes](../provenance/brickwright_source_hashes.json).

## Training

The teacher driver and archive code live in `code/brickwright-brickgpt/`. In `code/remote_project/`, `prepare_sft_data.py` extracts visible actions and splits by object. `prepare_transfer.py` packages the data. `cache_vision_features.py` and `prepare_token_cache.py` (or `prepare_token_cache_fast.py`) cache features and tokens. `select_curriculum.py` selects training examples.

The training scripts include `train_lora.py`, `train_epoch_2b.py` and `train_curriculum_2b.py`. The [training settings](../configs/sft.json) and [LoRA configuration](../configs/adapter_config.json) use `Qwen/Qwen3.5-2B` at revision `15852e8c16360a2fea060d615a32b45270f8a8fc`. The configuration specified one epoch. The evaluated checkpoint processed 4,108 of 4,317 selected decisions in 257 updates.

## Evaluation

`test_inference_server.py` serves the model. `evaluate_local_brickwright.py` runs the agent and tools. `experiment_driver.py` dispatches five concurrent tasks with separate build directories. Keep each [case](../data/evaluation_cases.json), model and seed separate.

`qwen35_generation.py` and `qwen35_sampling.py` implement the [decoding settings](../configs/evaluation.json). Thinking was disabled. Each run allowed 30 turns and 4,096 new tokens per turn, with temperature 0.7, top-p 0.8, top-k 20 and no presence or repetition penalty.

Success requires validation and export through `finalize`. `experiment_logic.py` compares actions while ignoring random call IDs and JSON key order. On the third consecutive identical action the driver logs the response and stops before executing it.
