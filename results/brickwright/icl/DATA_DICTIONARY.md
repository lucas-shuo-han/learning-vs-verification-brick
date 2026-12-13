# Combination results

[results_master.csv](results_master.csv) has one selected run per task and condition. Use all 20 tasks per condition for completion rates, including runs that reached the turn limit. [generation_attempts.csv](generation_attempts.csv) also includes five superseded infrastructure attempts.

| Fields | Interpretation |
|---|---|
| `pair_id`, `condition` | Fixed task and prompt condition (`0shot` or `2shot`) |
| `source_a`, `source_b`, `target_prompt` | Public source identifiers and shared target |
| `attempt` | Selected attempt. Five runs used `attempt-02` after infrastructure failures. |
| `finalized`, `accepted`, `stop_reason` | Export status, automated acceptance and reason for stopping. These checks do not measure design fidelity. |
| `turns`, `max_turns` | Decisions and limit. Pilot 001 allowed 200 turns, all others 100. |
| `validations`, `elapsed_seconds` | Validation count and wall time |
| `selected_run_known_cost_usd` | Estimated known cost of the selected run, excluding superseded attempts |
| `receipt_path`, `hero_path`, `three_views_path` | Paths relative to this directory. Final image paths are blank for incomplete runs. |

## Visual assessments

Only 37 exports received visual question answering (VQA) scores. A blank score means no final build was available. For paired comparisons use the 17 tasks with exports in both conditions.

- `vqa_scored` indicates whether the build was scored. `flat_vqa` is the fraction of yes answers. `gated_vqa` credits answers only when their prerequisites hold, such as the presence of an object before checking its attributes.
- `all_requirements_met` records whether every requirement passed. It is blank for incomplete runs.
- `paired_eligible` identifies tasks with two exports. `align_few_shot_vote_share` and `design_few_shot_vote_share` give the two-shot share of two votes with reversed presentation order (0, 0.5 or 1). Both rows repeat the same shares. Count each eligible pair once.

Use the relative paths above to locate files. Each request already includes prior messages, so concatenating request histories would duplicate earlier turns.
