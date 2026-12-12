# EXP-WO-001 Protocol: Checkpoint x Fixed-Prefix Proposal Audit

Status: **FROZEN before any model output was seen** (2026-12-11). The manifest sha256 values are in
`manifest/manifest_meta.json`, and `kaggle_kernel/main.py` refuses to run if they do not match.
Any change after the pilot is logged in §9 with its reason. Changes made because of the direction of a result are not allowed.

## 1. Data
- Source: the official **test** split of StableText2Brick (4,785 structures), cached locally. SFT used only the train split (3,789 retained train structures), so these structures are held out.
- Caption: index 0, the same as `brickexp.data._to_record`. Brick order is the dataset order, the same serialization SFT trained on.
- Stability: every dataset structure is stable by construction. We also re-ran the project connectivity checker (`checker.check`, without Gurobi) on all 300 selected structures, and 0 failed. We did not re-run Gurobi.
- Exclusions (counts in `manifest_meta.json`): 122 structures with more than 300 bricks (the prompt cap, which keeps sequences inside the SFT length regime), and 588 with no Type B position. Two positions are never used: j=0 (empty prefix) and j=n-1 (the gold continuation there is EOS, not a newline).

## 2. Target types
These use the same `brickexp.brick_reject.local_check` that inference uses.
- **Type A**: the gold brick j passes `local_check(line, occ(prefix), support=True)`.
- **Type B**: `local_check` returns exactly `unsupported`, meaning the brick fails only R2. The completed structure is a stable dataset structure (§1). For the whole test split, 100% of support-violating gold bricks are later connected to the ground (`results/v3/next/gold_veto.json`).

## 3. Sampling design (`prep_prefixes.py`, seed 20261211)
- Each structure contributes one matched A/B pair. B is chosen uniformly from the structure's Type B positions. A is the Type A position **in the same z-layer** that is closest in index to B (a same-z match was found for 100%).
  This design holds the structure, category, caption, complexity and height fixed, and approximately holds position fixed (median rel_pos A 0.394 vs B 0.399; mean z 5.34 for both).
- Structures are stratified by category: round-robin over the 21 categories, with a seeded shuffle inside each category. Small categories run out first (min 7 structures, max 17).
- **Main: 300 structures / 600 prefixes (300 A + 300 B), 21 categories.**
  **Pilot: the first 30 structures in the round-robin order / 60 prefixes (30 A + 30 B), 21 categories.** The pilot is a subset of main.
- Size justification:
  - (i) Cost. 600 prefixes x 32 draws x 2 checkpoints is about 38k short generations plus 1.2k teacher-forced passes. With prefix caching this is an estimated <1 GPU-hour on a T4, so all five checkpoints also fit.
  - (ii) Precision. With 300 clusters and a per-prefix SD of the paired difference of about 0.25 in a rate, the cluster SE is about 0.015, which gives an MDE of about 4 pp (80% power, alpha 0.05) per type. That is well below the effect sizes the paper discusses (e.g. -12.2 pp).
  - (iii) The pilot exists only to check correctness and timing. Its numbers are not used to choose the main size or the analysis.

## 4. Models
- LoRA snapshots on Qwen2.5-1.5B-Instruct from `results/long_A/final`: snap_237 (epoch 1) and snap_1185 (epoch 5) are primary. snap_474, snap_711 and snap_948 are auxiliary trend checkpoints (`EXTRA=True`).
- On GPU, each adapter is merged into fp16 exactly as in kernel abl-s2. The same merged weights are used for the NLL stage (HF transformers) and the sampling stage (vLLM).

## 5. Measurement (`audit_gpu.py`)
- Prompt: `chat_template(initial_messages(caption), add_generation_prompt=True) + "".join(b + "\n" for b in prefix)`. This is byte-identical to `brick_reject.py`.
- **M1 NLL**: teacher-forced on `tok(prompt) ++ tok(gold + "\n")`, using the token concatenation that generation sees.
  - We record per-token log-probs, the per-brick sum (`nll_brick`), the per-token mean (`nll_token`), and the sum without the newline token.
  - We also flag whether the joint tokenization differs (`joint_tokenization_agrees`).
- **Sampling**: K=32 draws per prefix with T=0.6, top_p=1, top_k=-1, max_tokens=24 and stop=["\n"], the same settings as the per-brick calls in brick_reject.
  - The seed of draw k is `seed_of("wo001", prefix_id, k)`. These seeds are the same for every checkpoint.
  - The verifier is off, every draw comes from the unchanged prefix, and no draw changes the prefix.

## 6. Metrics (`analyze.py`)
- **Classes** are mutually exclusive and cover every draw:
  - eos: empty output ended by EOS
  - syntax: truncated at 24 tokens, empty line, format, or dims
  - bounds
  - collision
  - support: passes R1, fails R2
  - compatible
  A non-empty line followed by EOS is classified by the line.
- **M1**: nll_brick, nll_token, pooled per-token NLL, and p(gold) = exp(-nll_brick).
- **M2**: unconditional rate of each class, plus the conditional support violation rate = support / (support + compatible), pooled.
- **M3**:
  - unique parsed candidates / parsed draws, where parsed = matches the brick regex, dims-invalid included
  - mode probability over all K draws, with EOS counted as a symbol
  - compatible rate
  - P(>=1 compatible in k draws) for k = 1, 4, 8, 32, using the unbiased estimator 1 - C(K-c,k)/C(K,k). At k=32 this is just an indicator.
  - Two auxiliary metrics: gold_hit (the draw equals the gold line) and the number of distinct compatible candidates.
- Each statistic is a ratio of sums over prefixes, with each prefix weighted equally for prefix means.

## 7. Statistics
- **Paired comparison**: ckpt 1185 minus 237 on the same prefixes, separately for each type. A prefix enters a paired metric only if both checkpoints have it.
- **DiD**: (Δ on B) - (Δ on A). This is the H1-specific test: is learning on conflicting targets strengthened beyond general fit?
- **95% CIs**: percentile cluster bootstrap that resamples structures, B=2000, numpy seed 0.
- No multiplicity correction. The headline set is fixed in advance: ΔNLL_brick DiD, Δrate_support (B and A), Δrate_compatible, Δmode_prob, and Δpass@8. Everything else is descriptive.
- We report missing records, filtering counts, and subcode counts. Prefixes are never dropped for being "hard".

## 8. Interpretation (from the work order §7)
"Clear" means the 95% CI excludes 0.
- **Outcome A**: DiD on NLL < 0 (B gains more), together with Δrate_support > 0 on B. This supports a behavior-level conflict between learned data patterns and the verifier.
- **Outcome B**: no clear rise in support rate, but Δmode_prob > 0 and/or Δunique < 0, together with Δpass@k < 0. This supports proposal concentration and retry inefficiency.
- **Outcome C**: both A and B hold.
- **Outcome D**: no clear checkpoint difference. The mechanism claim is then limited to the full pipeline (long-horizon error and fallback; see BC-001/BC-002).

Scope limits:
- This is not a training-data intervention, so no causal claim about data conflict is made.
- Fixed-prefix results describe the conditional proposal distribution on gold states. They do not describe on-policy states (see H3).

## 9. Run commands and change log
```
python results/exp_wo001/prep_prefixes.py                      # done, frozen
# Kaggle pilot (MODE="pilot") -> download /kaggle/working/raw -> results/exp_wo001/raw_pilot
python results/exp_wo001/analyze.py --raw results/exp_wo001/raw_pilot --manifest results/exp_wo001/manifest/prefixes_pilot.jsonl --out results/exp_wo001/analysis_pilot
# main: set MODE="main" (and id/title -> brickexp-wo001-main) in kaggle_kernel, push, then
python results/exp_wo001/analyze.py --raw results/exp_wo001/raw_main --manifest results/exp_wo001/manifest/prefixes_main.jsonl --out results/exp_wo001/analysis_main [--ckpts 237 474 711 948 1185]
```
Change log: (none)
