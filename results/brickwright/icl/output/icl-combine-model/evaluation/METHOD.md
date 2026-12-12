# Final-build evaluation and high-resolution images

Sources: [BrickBench paper §4.4 and Appendix B](https://arxiv.org/html/2610.12452v1#S4.SS4), [official VQA script](https://github.com/kulits/BrickAgent/blob/b3df55e36c669b22ef089b13db1ee841907d09b3/scripts/vqa.py), [official pairwise script](https://github.com/kulits/BrickAgent/blob/b3df55e36c669b22ef089b13db1ee841907d09b3/scripts/judge.py). The official scripts and paper HTML are saved in `reference/`; upstream code revision is pinned in `reference/upstream-tree.json`.

## Scope and provenance

Use the latest accepted, finalized attempt only: 37 final builds (20 few-shot, 17 zero-shot). The three zero-shot runs stopped by the 100-turn cap are not final builds; retain them separately as missing output, without inventing VQA or blind-test votes. Blind tests cover 17 pairs with two final builds. Original generation outcomes remain visible. `manifest.json` freezes record paths, source hashes, exported mesh hashes, target descriptions and missing outputs. Rendering uses the exact exported GLB, without rerunning or altering build code.

## Completion / VQA

Following the paper, decompose each target into atomic entity, attribute and relation yes/no questions with dependencies. Generate and freeze these 20 graphs from descriptions alone, before the judge sees any build images. DeepSeek creates the graphs; they are machine-generated rather than human annotations. Both conditions use the same frozen graph. Questions cover only explicit visible requirements; physical validity is kept separate.

One independent judge request per build receives eight separate views followed by the unmodified official VQA text filled with the new target and its questions. Yes/no answers are dependency-gated: a question earns credit only if it and all ancestors are yes. Report flat score, gated fraction and whether every question is satisfied. The last item is a strict graph-completion criterion, not a paper-defined threshold or physical-validity certificate. Mean VQA is conditional on final-build availability; report availability/20 separately.

## Anonymous preference

Use the official two questions separately: ALIGN includes the combined target; DESIGN withholds it and asks about piece usage/design by official-set standards. Each candidate is one four-view mosaic (four 1024px views tiled left-to-right). Each pair is queried twice per rubric in reversed A/B order. Initial order is deterministically randomized per pair. The judge sees only image data and the official question: no condition labels, examples, filenames, code, costs, turn counts or validation results. The private order map is stored locally and not sent.

The official prompt requests 1 or 2. For parsing, accept an unambiguous final line containing only 1 or 2, retaining any preceding explanation. At final aggregation, use the earliest saved response with such a choice, never the most favorable vote. Record its response path. Report raw votes, two-order agreement, vote share and order disagreement; a split vote is not a judge-permitted tie. No official reference anchors are used, so these are not official BrickBench ELO ratings. Preserve all raw requests/responses and errors. Never repeat a valid judgment merely because of its preference.

## Rendering and deliberate adaptations

The requested judge is `deepseek-v4-flash` through DS_API, replacing the paper's Gemma 4 31B; save each response's actual model and usage. The generation and judge model are related, so this is not an independent-human assessment and may have self-preference bias.

Initial requests allow 16,384 total output tokens and a 240-second provider timeout, with up to three provider/format attempts. A few reasoning-heavy requests exhausted the entire budget without a final answer. After the initial wave, only judgments still missing valid answers are recovered in one additional wave of up to three attempts, with 65,536 output tokens and a 900-second timeout. Successful judgments are reused; all truncated responses remain saved. Thinking stays at the provider default; `temperature=0` is requested but [DeepSeek documents that temperature is ignored in thinking mode](https://api-docs.deepseek.com/guides/thinking_mode/). No determinism is claimed.

The paper uses BrickNet's renderer. We use the exported BrickWright mesh and native pygfx/WGPU stack, with identical lighting/background/camera settings across all builds. Eight views use azimuths 0,90,180,270,45,135,225,315 degrees at 25-degree elevation, 1024×1024 each. Four-view comparison uses the first four. These are documented fixed cameras, not a claim of bit-for-bit reproduction of the paper's renderer.

All new images use white backgrounds and real geometry rendering. Deliver `front.png`, `side.png`, `top.png` as 2048×2048 orthographic projections, composed into `three_views.png` (6144×2112, including labels). `hero.png` is 3072×3072, 20-degree elevation, 40-degree perspective and 30 degrees to one side of the semantic front. A separate DeepSeek call sees four cardinal views and the target to select the semantic front; decisions are saved in `presentation_camera.json`. This affects presentation images only, never the fixed eight judge views or blind mosaics. Native-resolution rendering, no upscaling or generative editing. PNG metadata is 300 DPI; pixel dimensions specify resolution. `render.json` verifies dimensions, white corners and hashes. GPU work uses the shared render lock and one isolated renderer process per build.

At final export, center each hero's visible pixels on its original-size white canvas by translation only. Do not resize, stretch or repaint. Retain `hero_original.png` and translation/hash metadata. This layout step never modifies the images sent to the judge or the model's geometry.

## Files

- `renders/pair-NNN/{0shot,2shot}/`: high-resolution images, eight judge views, four-view mosaic, frozen source GLB and rendering receipt.
- `graphs/`: question graphs; `vqa/`: per-build answers and scores.
- `blind/`: anonymous comparison results; `private_blind_mapping.json`: local decoding map.
- `calls/`: exact sent messages/images, full responses, usage, parsing/API errors.
- `summary.json`, `RESULTS.md`, `vqa_results.csv`, `pairwise_results.csv`: automatically updated results.
- `status.json`, `run.log`: batch status and errors. Existing successful renders/calls resume without re-judging.
