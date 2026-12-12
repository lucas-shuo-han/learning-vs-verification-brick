# Response to Reviewers

We thank all reviewers for their careful reading. The final paper has been rewritten around a single research question: how a local step-level support verifier interacts with SFT on globally stable brick assemblies. By author decision we removed the theory box. BrickGPT is kept, but only as a separate decoding study (Sec. 4.3). We expanded the related work to about two pages (Sec. 2), added a hyperparameter table with a reason for each setting (Table 1), and added a fixed-prefix probe (Sec. 5.2) and live-rollout diagnostics (Sec. 5.3, Table 2). The main reported numbers are traced to result files in `paper/final/evidence/CLAIM_LEDGER.tsv`. "Not changed" marks requests we did not carry out.

Section numbers refer to the final paper: Sec. 1 Introduction, Sec. 2 Related Work, Sec. 3 Methods, Sec. 4 Main Results (4.3 BrickGPT), Sec. 5 Explaining the Interaction, Sec. 6 Discussion/Limitations/Conclusion. Appendices: A (hyperparameters, repository, M1/M2 counts), B (equilibrium solver, solver reconciliation, OpenCLIP calibration), C (sampler pseudocode, prefix protocol, audit, BrickGPT judges), D (pilots, distillation), E (BrickWright).

---

## Round 2 (V2 reviews, P78)

Pure praise rows, which need no response: R1-01 to R1-10, R2-01 to R2-06, R3-01 to R3-08, R4-01, R4-02, R4-04, R4-05, R5-01 to R5-06.

### Reviewer 1

| ID | Comment (short paraphrase) | Response | Where |
|---|---|---|---|
| R2-R1-11 | Fig. 4 text too small; labels overlap in panels (b), (c) | Changed: the multi-panel V2 Fig. 4 is gone. BrickGPT results and the audit/ablation panels are now two separate figures. | Fig. 4, Fig. 5 |
| R2-R1-12 | Fig. 3d hard to read | Changed: the V2 Fig. 3 panel layout was replaced. M1/M2 now share one figure, and full counts are in a table. | Fig. 3; App. A.3, Table 3 |
| R2-R1-13 | "CRN" never defined | Changed: the main text spells out "common random numbers", and the abbreviation is defined in App. C.1. | Sec. 4.3; App. C.1 |
| R2-R1-14 | Bolding in Table 2 inconsistent | Moot: the V2 BrickGPT table was removed. Its results are now given in Fig. 5 and the text. | Sec. 4.3 |
| R2-R1-15 | BrickWright appendix not relevant | Not changed: the appendix is kept (now App. E) because the Discussion cites it as an exploratory direction (interactive tool feedback). The abstract and contributions no longer depend on it. | Sec. 6; App. E |
| R2-R1-16 | Intro jumps into details too fast | Changed: the first three paragraphs now introduce constrained generation, the text-to-brick task and why local and global checks disagree. The research question follows. | Sec. 1 |
| R2-R1-17 | Main interaction from one training seed | Not changed: we could not train additional seeds within the course timeline. Limitations item 1 acknowledges this. | Sec. 6, Limitations (1) |
| R2-R1-18 | Sec. 3 says both lines use 3,789 structures / 5 epochs, but the pilot differs | Changed: the pilot is now described separately as one-epoch SFT on human and mixed splits, and Sec. 3 describes only the five-epoch run. | Sec. 4 (opening); App. D.1 |
| R2-R1-19 | 175 early-stopped runs without a denominator | Changed: App. C.3 now states that the 175 fallback structures come from 540 audited dev30 rollouts. Table 2 gives per-checkpoint fallback counts. | App. C.3; Table 2 |
| R2-R1-20 | Abstract says the support rule increases fragmentation, but Table 2 shows one-piece rate rising 22%→40% | Changed: the fragmentation claim was removed. Sec. 4.3 now states that the rule increases single-component connectivity from 13/60 to 24/60. | Abstract; Sec. 4.3 |
| R2-R1-21 | On a ratio scale, verification helps both equally (4.7× vs 4.9×) | Changed: we now report the interaction as additive and give the relative lifts (4.69× vs 4.89×) next to it in the abstract, contributions, Sec. 4.2 and Conclusion. | Abstract; Sec. 1; Sec. 4.2; Sec. 6 |
| R2-R1-22 | ep5 hits the 32-retry cap more often (134 vs 90); sampler may get stuck | Changed: this is now reported and used as part of the explanation. Sec. 4.2 gives 134 vs 90 cap hits. Sec. 5.3 and Table 2 analyse retry exhaustion and fallback. | Sec. 4.2; Sec. 5.3, Table 2; Table 3 |
| R2-R1-23 | Never shown that ep5 proposes more unsupported bricks | Changed: we added a 600-prefix probe (Pass@1, Pass@32, share of prefixes with no supported candidate) and live initial rejection rates (4.5% vs 7.7% per checked step). | Sec. 5.2, Fig. 6; Sec. 5.3, Table 2; App. C.2 |
| R2-R1-24 | Needs cleanup of details and claims | Changed: the paper was rewritten. Claims are scoped to "this training run", and causal language is limited (see Limitations 4–5). | Throughout; Sec. 6 |
| R2-R1-25 | Make Fig. 4 bigger, fix caption | Changed: the figure was replaced (see R2-R1-11), and the new captions state n and conditions. | Fig. 4, Fig. 5 |
| R2-R1-26 | Cut BrickWright appendix; show generated builds | Not changed: the BrickWright appendix is kept, and the main text still shows no generated Qwen builds. Fig. 1 is a schematic only. We did not have time to prepare a curated set of render examples. | — |
| R2-R1-27 | Run 2–3 training seeds | Not changed: not run within the course timeline. Limitations item 1 acknowledges this. | Sec. 6, Limitations (1) |
| R2-R1-28 | Count rejections by type per checkpoint | Changed (partly): Table 2 reports initial rejection rate per checked step, conflict episodes and recovery per checkpoint, and App. C.3 gives total support rejections (4,462). Rejections are not broken down by format, collision and support type per checkpoint. | Table 2; App. C.3 |
| R2-R1-29 | Try a higher retry cap | Not changed: not run within the course timeline. Limitations item 7 states that the retry cap was not swept. | Sec. 6, Limitations (7) |
| R2-R1-30 | Test delayed connectivity in a live sampler | Not changed: not run within the course timeline. Sec. 5.4 and Limitations item 8 state that it was tested offline only. | Sec. 5.4; Sec. 6, Limitations (8) |

### Reviewer 2

| ID | Comment (short paraphrase) | Response | Where |
|---|---|---|---|
| R2-R2-07 | Do results hold across training seeds? | Not changed: we could not run new training seeds within the course timeline. Limitations item 1 acknowledges this. | Sec. 6, Limitations (1) |
| R2-R2-08 | Larger evaluation set? | Not changed: no larger set was run. The held-out M2 set (42 prompts, all 21 categories) is still reported. Limitations item 2 acknowledges the modest split sizes. | Sec. 4.2; Sec. 6, Limitations (2) |
| R2-R2-09 | How is bias from OpenCLIP/VLM judges reduced? | Changed: OpenCLIP is calibrated against two blind VLM judges (balanced accuracy 0.829). The BrickGPT judges are checked with a mismatched-caption control, and both judges are reported. The remaining reliance on automated judges is listed in Limitations item 3. | Sec. 3.3; App. B.3; App. C.4; Limitations (3) |
| R2-R2-10 | Explain choice of rejection budgets and retry limits | Changed: Table 1 gives a rationale per setting, and Sec. 3.2 defines B, C_step and fallback. The rationale for the specific values is short ("spans open-loop decoding to bounded retry caps"). | Table 1; Sec. 3.2 |
| R2-R2-11 | More training seeds | Not changed: see R2-R2-07. | Limitations (1) |
| R2-R2-12 | Support-rule ablation on a larger held-out set | Not changed: the ablation is still on dev30 (30 prompts). Limitations item 2 acknowledges this. | Sec. 5.1; Limitations (2) |
| R2-R2-13 | Small human evaluation | Not changed: not run within the course timeline. Limitations item 3 acknowledges this. | Limitations (3) |
| R2-R2-14 | Compare verification methods under equal compute | Not changed: no compute-matched comparison was run. Limitations item 6 states that the BrickGPT conditions differ in decoding rules and compute budgets. | Limitations (6); App. C.1 |
| R2-R2-15 | Table of main hyperparameters with reasons | Changed: added. | Table 1 |
| R2-R2-16 | More visual examples of successes and failures | Not changed: no generated Qwen builds are shown. Only Fig. 1 (schematic) and the BrickWright examples in App. E are included. | — |

### Reviewer 3

| ID | Comment (short paraphrase) | Response | Where |
|---|---|---|---|
| R2-R3-09 | Related work only ~2/3 page | Changed: expanded to three subsections (about two pages). | Sec. 2 |
| R2-R3-10 | Related work lists citations without relating them | Changed: each subsection now ends with how our setting differs: non-monotone physical feasibility vs prefix-monotone grammars, and verifier–training misalignment vs prior sharpening analyses. | Sec. 2.2, 2.3 |
| R2-R3-11 | No hyperparameter table with reasons | Changed: added. | Table 1 |
| R2-R3-12 | Sampling temperature never stated | Changed: temperature 0.6 and top-p 1.0 are stated, with top-k off in the appendix. | Table 1; App. A.1; Alg. 1 |
| R2-R3-13 | Physics equation symbols undefined | Changed: App. B.1 was rewritten to match the solver code, and every variable and constant in it is now defined. The main text keeps only the SFT loss. | Sec. 3.1; App. B.1 |
| R2-R3-14 | Rejection sampler not re-implementable | Changed: we added full pseudocode with budgets, caps, fallback and truncation handling. | Sec. 3.2; App. C.1, Alg. 1 |
| R2-R3-15 | Fragmentation claim contradicts Table 2 | Changed: see R2-R1-20. | Abstract; Sec. 4.3 |
| R2-R3-16 | Ablation "reversal" comes from both checkpoints getting worse | Changed: Sec. 5.1 now says this explicitly (33/90→6/90 for ep1, 17/90→10/90 for ep5). It concludes only that the rule is needed to prevent floating bricks. | Sec. 5.1; Fig. 4 caption |
| R2-R3-17 | No interaction on joint success; headline applies only to physical validity | Changed: Sec. 4.2 reports I_J = +1.1 pp [−2.6, 4.8]. The abstract and contributions now speak of the "additive physical-validity gain". | Abstract; Sec. 4.2 |
| R2-R3-18 | Effect driven by fallback frequency; partly about fallback policy | Changed: Sec. 5.3 and Table 2 now identify retry exhaustion into unchecked fallback as the main difference (80.0% vs 58.9%) and report validity with and without fallback. Limitations item 5 notes the decomposition is descriptive only. | Sec. 5.3, Table 2; Limitations (5) |
| R2-R3-19 | Checkpoints differ in LR schedule and output diversity | Changed (partly): Limitations item 1 states that checkpoint progression is confounded with the optimisation schedule. Output concentration is now measured directly (Sec. 5.2). No separately trained 1-epoch model was run. | Limitations (1); Sec. 5.2 |
| R2-R3-20 | Only one training seed | Not changed: see R2-R1-17. | Limitations (1) |
| R2-R3-21 | Paper covers too much | Changed: the paper is rewritten around one research question. The V1 provenance groups were moved to App. D, and BrickGPT is framed as a separate study. BrickWright and the distillation results stay in the appendix and are mentioned briefly in the Discussion. | Sec. 1; Sec. 3.4; Sec. 6 |
| R2-R3-22 | BrickGPT cannot test the training-vs-verification claim | Changed: we agree. Sec. 4.3 now says it is "a separate decoding study on fixed weights rather than a replication", and Limitations item 6 repeats this. | Sec. 4.3; Limitations (6) |
| R2-R3-23 | BrickWright appendix is an unrelated project | Not changed: kept as App. E for the Discussion's interactive-feedback direction. No headline claim depends on it. | App. E |
| R2-R3-24 | Repo lacks BrickGPT, delayed-connectivity and BrickWright code/data | Changed (partly): the repository now contains the BrickGPT decoding and judging code and results, and the delayed-connectivity code and results. Appendix E now has code, selected records and offline reproduction in `results/brickwright/`. Full traces are excluded. | `results/v3/mech1/`; `results/v3/next/`; App. A.2 |
| R2-R3-25 | Repo paper folder and README out of date | Changed: the repository has the final paper and its source, and the README was rewritten for it. | `README.md`; `paper/final/` |
| R2-R3-26 | Report how often each checkpoint falls back | Changed: reported on dev30 (Table 2) and on M1 (134/90 cap hits, 50/35 budget exhaustion). | Table 2; Sec. 4.2; Table 3 |
| R2-R3-27 | Rerun with a different fallback policy | Not changed: not run within the course timeline. Rule-off fallback rates are reported, and Limitations item 7 states that the fallback policy was not varied. | Table 2; Limitations (7) |
| R2-R3-28 | Run delayed connectivity live | Not changed: see R2-R1-30. | Limitations (8) |
| R2-R3-29 | Repo should reproduce every figure and table | Changed (partly): the README maps each main figure and Table 2 to its data and script, and a script checks 36 reported results against the frozen outputs. Appendix E has a separate command for Figures 8–9 and Tables 5–8. Some main-paper figure styling remains outside the repository. | `README.md`; `docs/REPRODUCIBILITY.md` |
| R2-R3-30 | Update README | Changed: rewritten. | `README.md` |
| R2-R3-31 | Evaluate intermediate checkpoints for a trend | Changed (partly): validation loss is reported at ep1, ep2 and ep5 (Sec. 4.1). App. D.1 lists open-loop validity at five logged checkpoints under the historical evaluator. The full budget sweep was run only for ep1 and ep5. | Sec. 4.1; App. D.1 |
| R2-R3-32 | Another seed or separately trained 1-epoch model | Not changed: not run within the course timeline. Limitations item 1 acknowledges this. | Limitations (1) |
| R2-R3-33 | Title and abstract should say the finding concerns physical validity | Changed in abstract, title not changed: the abstract specifies the "additive physical-validity gain" and reports the joint-success result. The title remains general. | Abstract |
| R2-R3-34 | Expand related work to 2–3 pages with explicit contrasts | Changed: see R2-R3-09/10. | Sec. 2 |
| R2-R3-35 | Hyperparameter table with reasons | Changed: added. | Table 1 |

### Reviewer 4

| ID | Comment (short paraphrase) | Response | Where |
|---|---|---|---|
| R2-R4-03 | Reinforce novelty by contrasting prior work | Changed: see R2-R3-10. | Sec. 2.2, 2.3 |
| R2-R4-06 | No table of training parameters | Changed: added. | Table 1; App. A.1 |
| R2-R4-07 | No pseudocode for BrickGPT rollback | Not changed: the Qwen rejection-fallback sampler now has pseudocode (Alg. 1). The BrickGPT conditions (H, S, G6, SG, G0) are specified only in prose. | App. C.1 |
| R2-R4-08 | Sections repeat each other | Changed: the paper was rewritten and repeated results sections were merged. Key numbers still appear in the abstract, contributions and conclusion. | Throughout |
| R2-R4-09 | Why is Fig. 6 in the appendix? | Changed: the delayed-connectivity figure is now in the main text. | Sec. 5.4, Fig. 7 |
| R2-R4-10 | BrickWright appendix distant from the paper | Not changed: see R2-R3-23. | App. E |
| R2-R4-11 | Page 12 sparse | Changed: the paper was laid out again, and the sparse page is gone. | — |
| R2-R4-12 | Appendix A incomplete | Changed: App. A now has the full configuration, repository scope and complete M1/M2 cell counts. | App. A |
| R2-R4-13 | Eqs. (1), (2) have undefined variables | Changed: see R2-R3-13. The interaction I_P is defined in Sec. 3.4. | Sec. 3.4; App. B.1 |
| R2-R4-14 | No hyperparameter table for main experiments | Changed: added. | Table 1 |
| R2-R4-15 | Some statements unclear or unjustified | Changed: wording was revised throughout. Causal claims are limited, for example "fit the view … without causally isolating" (Sec. 5.3). | Sec. 5.3; Limitations |
| R2-R4-16 | Some claims unsupported | Changed: the fragmentation claim was removed, the reported numbers are traced in the claim ledger, and the last sentence of the Conclusion now says "a promising direction" instead of "essential". | Abstract; Sec. 6 |
| R2-R4-17 | Training-parameter table with justifications | Changed: added. | Table 1 |
| R2-R4-18 | BrickGPT rollback pseudocode | Not changed: see R2-R4-07. | App. C.1 |
| R2-R4-19 | Replace repetition with deeper interpretation | Changed: Sec. 5 is new interpretive analysis (audit, ablation, prefix probe, rollouts). | Sec. 5 |
| R2-R4-20 | Integrate Fig. 6 into the paper | Changed: see R2-R4-09. | Sec. 5.4 |
| R2-R4-21 | Explain BrickWright's link to the research question | Changed (partly): the Discussion places it under "interactive verification" as an alternative to rigid per-step rejection. App. E itself does not discuss the link. | Sec. 6 |
| R2-R4-22 | Fix pagination of page 12 | Changed: see R2-R4-11. | — |
| R2-R4-23 | Extend Appendix A | Changed: see R2-R4-12. | App. A |
| R2-R4-24 | Table defining variables in Eqs. (1), (2) | Not changed: there is no separate symbol table. Symbols are defined where they are first used. | Sec. 3; App. B.1 |
| R2-R4-25 | Table of every hyperparameter with justifications | Changed: Table 1 covers the main settings, and App. A.1 and Alg. 1 give the remaining sampler details. | Table 1; App. A.1 |
| R2-R4-26 | Explain the fixed verification budget | Changed: Sec. 3.2 now defines the global budget B, the per-step cap and the fallback. | Sec. 3.2 |
| R2-R4-27 | Weaken claims to match evidence | Changed: we added the qualifier "in this training run", report relative lifts next to the additive interaction, and list eight limitations. | Abstract; Sec. 5; Sec. 6 |

### Reviewer 5

| ID | Comment (short paraphrase) | Response | Where |
|---|---|---|---|
| R2-R5-07 | Ablation reversal does not fully explain the interaction | Changed: Sec. 5.1 now presents the ablation as evidence that the rule matters and that both checkpoints lose validity. The explanation now rests on the prefix probe and rollout diagnostics (Secs. 5.2–5.3). | Sec. 5.1–5.3 |
| R2-R5-08 | Uncertain due to one run, dev set, retry/fallback | Changed (partly): fallback is now measured directly (Table 2). The single training run and dev-set size are not changed and are listed in Limitations items 1, 2 and 5. | Table 2; Limitations (1, 2, 5) |
| R2-R5-09 | Proxy recovers only 7/13 valid positives; discuss in main text | Changed (partly): the 7/13 figure is now stated in Sec. 3.3. Its consequences for J_clip are not discussed further. | Sec. 3.3 |
| R2-R5-10 | Calibrated OpenCLIP decision vs top-1 recognition unclear | Changed: Sec. 3.3 and App. B.3 now state the rule. S_clip is 1 when the target category scores close to or above the best of the other 20 categories, using a calibrated margin of −0.0062. This is a slightly relaxed form of top-1 category recognition. | Sec. 3.3; App. B.3 |
| R2-R5-11 | Fragmentation claim contradicts Table 2 | Changed: see R2-R1-20. The Conclusion no longer makes the claim. | Abstract; Sec. 4.3; Sec. 6 |
| R2-R5-12 | Refine the main explanation | Changed: Sec. 5 was restructured as audit → ablation → prefix probe → live rollouts → design implication. | Sec. 5 |
| R2-R5-13 | Repeat ablation on fresh held-out prompts | Not changed: not run. Limitations item 2 acknowledges this. The prefix probe does use held-out test structures. | Limitations (2); App. C.2 |
| R2-R5-14 | Report retry-cap and fallback frequency per checkpoint | Changed: see R2-R3-26. | Table 2; Sec. 4.2 |
| R2-R5-15 | Separate what experiments demonstrate from what they suggest | Changed: Sec. 5.3 ends by stating that the observations "fit the view … without causally isolating exposure from recovery shares". Limitations items 4–5 mark the non-significant and descriptive parts. | Sec. 5.3; Limitations (4, 5) |

---

## Round 1 (V1 reviews, P42)

Pure praise rows, which need no response: R1-01, R1-02, R1-04, R1-05, R1-06, R3-01, R3-02, R4-01, R4-02, R5-01, R5-02, R6-01, R6-02, R7-01, R7-02.

V1 studied data provenance (groups A/B/C) with one-epoch SFT. In the final paper that work is reduced to a pilot summary in App. D.1, so several comments now refer to removed content.

### Reviewer 1

| ID | Comment (short paraphrase) | Response | Where |
|---|---|---|---|
| R1-R1-03 | "Structural shortcut" wording is inappropriate for SFT | Moot: the term and the framing were removed. | — |
| R1-R1-07 | Explanations stated as findings but untested | Changed: the underfitting explanation was tested by a five-epoch run with a validation-loss curve. The new explanation is tested by audit, ablation, prefix probe and rollouts. | Sec. 4.1; Sec. 5 |
| R1-R1-08 | Paper and repo README disagree on 0/82 | Changed: the README no longer discusses 0/82. The paper presents it only as a one-epoch pilot result that motivated longer training. | Sec. 4; App. D.1 |
| R1-R1-09 | Pooled statistics count prompts twice | Changed: all CIs use prompt-clustered bootstrap over per-prompt seed averages. | Sec. 3.4 |
| R1-R1-10 | "Statistically indistinguishable" ≠ same | Changed: the pilot mixture comparison is now described as "statistically inconclusive" (p = 0.46). | App. D.1 |
| R1-R1-11 | 0/82 not based on all trained models | Changed: App. D.1 states that the 82 judged structures come from four runs and that 35 valid outputs from two runs were not judged. | App. D.1 |
| R1-R1-12 | Undiscussed B vs C confounds | Moot: refers to V1 group B/C comparison, now removed. | — |
| R1-R1-13 | Teacher pipeline, diversity filter, prompts missing | Moot: the V1 teacher-data pipeline is no longer part of the paper's claims. It is mentioned only in the pilot summary and the AI-use statement. | App. D.1 |
| R1-R1-14 | Eq. 1 symbols undefined | Changed: see R2-R3-13. | App. B.1 |
| R1-R1-15 | k overloaded | Changed: the budget is now B, LoRA rank is r, and k appears only as top-k. One remaining use, k = 0 for open-loop, appears in the distillation appendix. | Table 1; App. D.2 |
| R1-R1-16 | LoRA alpha, dropout, target modules, temperature, top-p only in code | Changed: all are now stated. | Table 1; App. A.1 |
| R1-R1-17 | Rank and LR never tuned | Not changed: no sweep was run. Table 1 gives the rationale, and Limitations item 7 states that neither was swept. | Table 1; Limitations (7) |
| R1-R1-18 | "Standard metrics hide collapse" tested only with IoU | Moot: refers to V1 IoU analysis, now removed. | — |
| R1-R1-19 | Fig. 6 shows 96-sample model, not main models | Moot: refers to a V1 figure, now removed. | — |
| R1-R1-20 | 90% Opus recognition from 10 samples | Moot: refers to V1 content, now removed. | — |
| R1-R1-21 | BrickWright remark lacks artifacts but supports abstract claim | Changed: the abstract no longer cites BrickWright. App. E documents the experiment, and App. A.2 points to the offline reproduction materials. | App. A.2; App. E |
| R1-R1-22 | Fig. 2 caption, "DeepSeek A/B" labels, Fig. 4 axis unit | Moot: refers to V1 figures, now removed. | — |
| R1-R1-23 | Too long and repetitive | Changed: rewritten. | Throughout |
| R1-R1-24 | Phrases read like unedited LLM output | Changed: rewritten, and the cited phrase is gone. | Throughout |
| R1-R1-25 | Repo does not match paper; no end-to-end reproduction | Changed (partly): the repository was reorganized around the final paper, with code, prompts, training targets, raw Qwen generations, and checkpoints. The numbers can be checked on a CPU. We have not rerun the full GPU pipeline from a clean clone. | `docs/REPRODUCIBILITY.md`; App. A.2 |
| R1-R1-26 | No small dataset for quick end-to-end test | Not changed: we did not prepare a separate small end-to-end test set. The CPU check in the README runs on the frozen results. | `README.md` |
| R1-R1-27 | Blind-judge collision-failed and unjudged outputs | Changed (partly): in the main study, S_clip is computed on all 2,412 outputs, including the 1,879 that failed the physical check in the scoring table. The V1 unjudged outputs were not re-judged. | Sec. 3.3; App. B.3 |
| R1-R1-28 | Train a 3–5 epoch run to test underfitting | Changed: a five-epoch run is now the main experiment. | Sec. 3.1; Sec. 4.1 |
| R1-R1-29 | B−C difference with a CI | Moot: refers to V1 group comparison, now removed. | — |
| R1-R1-30 | Paired per-prompt tests or bootstrap over prompts | Changed: we use a prompt-clustered bootstrap. Prefix pairs are resampled together. | Sec. 3.4; App. C.2 |
| R1-R1-31 | Small LR sweep | Not changed: not run within the course timeline. Limitations item 7 acknowledges this. | Limitations (7) |
| R1-R1-32 | IoU sample sizes and below-chance AUROC | Moot: refers to V1 IoU analysis, now removed. | — |
| R1-R1-33 | Add CLIP score and a ~50-sample human check | Changed (partly): an OpenCLIP proxy was added and calibrated. No human check was run (Limitations item 3). | Sec. 3.3; App. B.3; Limitations (3) |
| R1-R1-34 | Cut abstract to ~150 words, state numbers once | Changed (partly): the abstract is about half its V1 length (still over 150 words), and most numbers appear once in it. | Abstract |
| R1-R1-35 | README section and ~20-example test set | Changed (partly): the README now has a reproduction section. There is no separate 20-example test set. | `README.md` |

### Reviewer 3

| ID | Comment (short paraphrase) | Response | Where |
|---|---|---|---|
| R1-R3-03 | Recognition evaluated only on physics-valid outputs | Changed: see R1-R1-27. | Sec. 3.3 |
| R1-R3-04 | Underfitting explanation not established | Changed: see R1-R1-28. | Sec. 4.1 |
| R1-R3-05 | Provenance conclusions too strong | Moot: the provenance question was dropped. The pilot reports mixture differences as inconclusive. | App. D.1 |
| R1-R3-06 | Single VLM judge sharing a family with a teacher | Changed: two blind VLM judges from different families (Claude, Qwen2.5-VL) are used. | Sec. 3.3; App. C.4 |
| R1-R3-07 | Category recognition ≠ caption satisfaction | Changed (partly): for Qwen, S_clip still tests category recognition only, and App. B.3 says so. The BrickGPT study adds a 1–5 prompt-match rating from the Claude judge. | App. B.3; Sec. 4.3 |
| R1-R3-08 | Physics formulation hard to follow | Changed: the full formulation is in App. B.1 and was rewritten to match the solver code, and the main text explains validity in words with Fig. 1. | Sec. 3.3; Fig. 1; App. B.1 |
| R1-R3-09 | Validation loss only at end | Changed: we added a validation-loss curve. | Sec. 4.1, Fig. 2 |
| R1-R3-10 | Checkpoints not released; Gurobi license needed | Changed (partly): the ep1 and ep5 LoRA adapters are in the `checkpoints-v1` release, and precomputed solver outputs are included so the statistics can be checked without Gurobi. Re-solving still needs a license. | App. A.2; `checkpoints-v1` |
| R1-R3-11 | Longer run and recognition at several checkpoints | Changed (partly): see R2-R3-31. Semantic evaluation was run at ep1 and ep5 only. | Sec. 4.1; App. D.1 |
| R1-R3-12 | Complete paired Gemini experiment | Not changed: not run. The provenance question it addressed was dropped. | — |
| R1-R3-13 | Second judge or human evaluation | Changed (partly): a second VLM judge was added. No human evaluation was run (Limitations item 3). | App. C.4; Limitations (3) |
| R1-R3-14 | Diagram of force/torque balance | Not changed: Fig. 1 illustrates support during assembly, not force balance. | — |
| R1-R3-15 | Clarify that the verifier checks static equilibrium under simplified assumptions | Changed (partly): validity is defined as static equilibrium under gravity with the BrickGPT force model, whose assumptions are listed in App. B.1. There is no explicit caveat that this is not general structural safety. | Sec. 3.3; App. B.1 |
| R1-R3-16 | State SFT objective and verifier roles | Changed: the SFT loss is given (Sec. 3.1). The verifier is applied only at inference (Sec. 3.2) and in the training-data audit (Sec. 5.1), and is not used during training. | Sec. 3.1, 3.2; Sec. 5.1 |
| R1-R3-17 | Minimal install command for CPU reproduction | Changed: the README gives a one-line install and a one-line check command. | `README.md` |

### Reviewer 4

| ID | Comment (short paraphrase) | Response | Where |
|---|---|---|---|
| R1-R4-03 | Learned little shape, or recognisable objects filtered out? | Changed: see R1-R1-27. | Sec. 3.3 |
| R1-R4-04 | Cannot trace 82 judged objects to runs | Changed: see R1-R1-11. | App. D.1 |
| R1-R4-05 | Fig. 2 caption axis orientation | Moot: refers to a V1 figure, now removed. | — |
| R1-R4-06 | Human blind judging of valid/invalid objects | Not changed: not run within the course timeline. Limitations item 3 acknowledges this. | Limitations (3) |
| R1-R4-07 | Report count of valid-and-recognisable outputs | Changed: joint success J_clip is reported. | Sec. 4.2; Table 3 |
| R1-R4-08 | Compare prompt by prompt | Changed: the same prompts and seeds are used across cells, and CIs are prompt-clustered. Fixed-prefix comparisons are paired by structure. | Sec. 3.4; App. C.2 |

### Reviewer 5

| ID | Comment (short paraphrase) | Response | Where |
|---|---|---|---|
| R1-R5-03 | Rejected outputs might resemble targets | Changed: see R1-R1-27. | Sec. 3.3 |
| R1-R5-04 | Provenance results inconclusive | Moot: the provenance question was dropped. App. D.1 reports it as inconclusive. | App. D.1 |
| R1-R5-05 | Evaluate recognisability of physics-failed structures | Changed: see R1-R1-27. | Sec. 3.3 |
| R1-R5-06 | Use paired dataset for AI vs human comparison | Not changed: see R1-R3-12. | — |
| R1-R5-07 | Multiple runs for consistency | Not changed: one training run only. Limitations item 1 acknowledges this. | Limitations (1) |

### Reviewer 6

| ID | Comment (short paraphrase) | Response | Where |
|---|---|---|---|
| R1-R6-03 | Abstract ~400 words, headline buried | Changed: see R1-R1-34. | Abstract |
| R1-R6-04 | Small evaluation sets, two seeds per group | Not changed: there is still one training run, and split sizes are modest. Limitations items 1–2 acknowledge this. | Limitations (1, 2) |
| R1-R6-05 | Appendix H explorations lack a roadmap | Moot: App. H was removed. Sec. 3.4 now lists the five protocols and their roles. | Sec. 3.4 |
| R1-R6-06 | Single Claude judge, self-preference risk | Changed: see R1-R3-06. A mismatched-caption control is also reported. | App. C.4 |
| R1-R6-07 | Selection bias not disentangled from underfitting | Changed: see R1-R1-27 and R1-R1-28. | Sec. 3.3; Sec. 4.1 |
| R1-R6-08 | Lead abstract with the headline | Changed (partly): the headline result appears in the fourth sentence, after a three-sentence setup. | Abstract |
| R1-R6-09 | Move visual failure examples to page 1–2 | Not changed: Fig. 1 on page 1–2 is a schematic, and generated failure examples are not shown in the main text. | Fig. 1 |
| R1-R6-10 | Trim App. H to 3–4 explorations | Moot: App. H was removed. The appendices are now organised as A–E. | Appendices |
| R1-R6-11 | Second judge; judge collision-failed outputs | Changed: see R1-R3-06 and R1-R1-27. | Sec. 3.3; App. C.4 |
| R1-R6-12 | Add "what this does not show" paragraph | Changed: we added a Limitations paragraph with eight items. | Sec. 6, Limitations |

### Reviewer 7

| ID | Comment (short paraphrase) | Response | Where |
|---|---|---|---|
| R1-R7-03 | One judge, only physics-passing builds | Changed: see R1-R3-06 and R1-R1-27. | Sec. 3.3; App. C.4 |
| R1-R7-04 | Abstract numbers repeated in Sec. 6 | Changed (partly): the abstract was shortened. Key numbers (−12.2 pp, 86.0%, 1.27%) still recur in the contributions and conclusion. | Abstract; Sec. 1; Sec. 6 |
| R1-R7-05 | Only final validation loss given | Changed: see R1-R3-09. | Fig. 2 |
| R1-R7-06 | Eq. 1 does not state connection force capacity | Changed: App. B.1 now gives the stud holding capacity, 0.98 N. | App. B.1 |
| R1-R7-07 | LoRA alpha/dropout missing; LR not justified | Changed: both are now stated, and the LR is given with a rationale. | Table 1 |
