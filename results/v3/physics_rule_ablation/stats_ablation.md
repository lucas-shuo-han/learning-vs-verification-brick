# Rule ablation: step below-support rule (R2) on/off at B=50

Outputs: 540 = 2 checkpoints x 3 conditions x 3 seed(s) [0, 1, 2] x 30 dev30 prompts (90 rows per cell).
V = corrected Gurobi verdict on the final structure. S = frozen-OpenCLIP top-1 (exploratory).
J = V x S. Rates are per-prompt seed-means; CI = 95% percentile bootstrap over the 30 prompts.

## Physical validity V (Gurobi)

| ckpt | B=0 | B=50, R2 on | B=50, R2 off |
|---|---|---|---|
| ep1 | 0.078 [0.033,0.133] (7/90) | 0.367 [0.244,0.489] (33/90) | 0.067 [0.022,0.133] (6/90) |
| ep5 | 0.033 [0.000,0.089] (3/90) | 0.189 [0.089,0.300] (17/90) | 0.111 [0.044,0.189] (10/90) |

- verification gain ep1, B50_sup −B0: +0.289 [+0.156,+0.433]
- verification gain ep1, B50_nosup −B0: -0.011 [-0.089,+0.067]
- verification gain ep5, B50_sup −B0: +0.156 [+0.067,+0.256]
- verification gain ep5, B50_nosup −B0: +0.078 [+0.011,+0.144]
- training gain ep5 −ep1 at B0: -0.044 [-0.111,+0.022]
- training gain ep5 −ep1 at B50_sup: -0.178 [-0.322,-0.044]
- training gain ep5 −ep1 at B50_nosup: +0.044 [-0.044,+0.133]
- interaction under **B50_sup**: -0.133 [-0.289,+0.022] (n=30)
- interaction under **B50_nosup**: +0.089 [+0.000,+0.178] (n=30)
- **change in interaction** (new − old): +0.222 [+0.089,+0.356] (n=30); old -0.133, new +0.089

## Joint success J = V x S_clip

| ckpt | B=0 | B=50, R2 on | B=50, R2 off |
|---|---|---|---|
| ep1 | 0.000 [0.000,0.000] (0/90) | 0.011 [0.000,0.033] (1/90) | 0.000 [0.000,0.000] (0/90) |
| ep5 | 0.000 [0.000,0.000] (0/90) | 0.022 [0.000,0.056] (2/90) | 0.000 [0.000,0.000] (0/90) |

- verification gain ep1, B50_sup −B0: +0.011 [+0.000,+0.033]
- verification gain ep1, B50_nosup −B0: +0.000 [+0.000,+0.000]
- verification gain ep5, B50_sup −B0: +0.022 [+0.000,+0.056]
- verification gain ep5, B50_nosup −B0: +0.000 [+0.000,+0.000]
- training gain ep5 −ep1 at B0: +0.000 [+0.000,+0.000]
- training gain ep5 −ep1 at B50_sup: +0.011 [+0.000,+0.033]
- training gain ep5 −ep1 at B50_nosup: +0.000 [+0.000,+0.000]
- interaction under **B50_sup**: +0.011 [+0.000,+0.033] (n=30)
- interaction under **B50_nosup**: +0.000 [+0.000,+0.000] (n=30)
- **change in interaction** (new − old): -0.011 [-0.033,+0.000] (n=30); old +0.011, new +0.000

## Semantic recognition S (OpenCLIP top-1)

| ckpt | B=0 | B=50, R2 on | B=50, R2 off |
|---|---|---|---|
| ep1 | 0.067 [0.011,0.144] (6/90) | 0.133 [0.033,0.256] (12/90) | 0.144 [0.044,0.267] (13/90) |
| ep5 | 0.211 [0.100,0.333] (19/90) | 0.189 [0.089,0.311] (17/90) | 0.189 [0.078,0.311] (17/90) |

- verification gain ep1, B50_sup −B0: +0.067 [+0.011,+0.133]
- verification gain ep1, B50_nosup −B0: +0.078 [+0.022,+0.156]
- verification gain ep5, B50_sup −B0: -0.022 [-0.089,+0.056]
- verification gain ep5, B50_nosup −B0: -0.022 [-0.089,+0.056]
- training gain ep5 −ep1 at B0: +0.144 [+0.056,+0.244]
- training gain ep5 −ep1 at B50_sup: +0.056 [-0.000,+0.122]
- training gain ep5 −ep1 at B50_nosup: +0.044 [-0.022,+0.111]
- interaction under **B50_sup**: -0.089 [-0.178,+0.000] (n=30)
- interaction under **B50_nosup**: -0.100 [-0.189,-0.011] (n=30)
- **change in interaction** (new − old): -0.011 [-0.044,+0.022] (n=30); old -0.089, new -0.100

## Verdict resolution and sensitivity

| ckpt | condition | confirmed valid | confirmed invalid | unresolved | missing | V (unresolved=invalid) | V (unresolved=valid) |
|---|---|---|---|---|---|---|---|
| ep1 | B0 | 7 | 83 | 0 | 0 | 0.078 | 0.078 |
| ep1 | B50_sup | 33 | 57 | 0 | 0 | 0.367 | 0.367 |
| ep1 | B50_nosup | 6 | 84 | 0 | 0 | 0.067 | 0.067 |
| ep5 | B0 | 3 | 87 | 0 | 0 | 0.033 | 0.033 |
| ep5 | B50_sup | 17 | 73 | 0 | 0 | 0.189 | 0.189 |
| ep5 | B50_nosup | 10 | 80 | 0 | 0 | 0.111 | 0.111 |

Sensitivity: unresolved Gurobi verdicts counted as **valid** instead of invalid.
- ep1: B0 0.078 [0.033,0.133]  B50_sup 0.367 [0.244,0.489]  B50_nosup 0.067 [0.022,0.133]
- ep5: B0 0.033 [0.000,0.089]  B50_sup 0.189 [0.089,0.300]  B50_nosup 0.111 [0.044,0.189]
- ep5 minus ep1 at B0: -0.044 [-0.111,+0.022]
- ep5 minus ep1 at B50_sup: -0.178 [-0.322,-0.044]
- ep5 minus ep1 at B50_nosup: +0.044 [-0.044,+0.133]
- change in interaction (new minus old): +0.222 [+0.089,+0.356] (old -0.133 -> new +0.089)

## Rejection reasons (every candidate the validator saw)

| ckpt | condition | unsupported | collision | out_of_bounds | dims | format | truncated | eos | total candidates |
|---|---|---|---|---|---|---|---|---|---|
| ep1 | B50_sup | 1977 | 696 | 62 | 0 | 0 | 0 | 0 | 11177 |
| ep1 | B50_nosup | 0 | 1543 | 299 | 1 | 3 | 0 | 0 | 21125 |
| ep5 | B50_sup | 2485 | 724 | 6 | 0 | 0 | 0 | 0 | 8126 |
| ep5 | B50_nosup | 0 | 1958 | 1 | 0 | 0 | 0 | 0 | 14477 |

`unsupported` is R2. It must be 0 in B50_nosup and 0 in B0 (B0 never consults the rule).
The other five are R1 and must stay non-zero in every condition that runs the loop.

## Mechanism and cost (M1-style table)

| ckpt | condition | bricks | tokens | validator calls | rejections used | prompts with >=1 rejection | end=reject_exhausted | fallback budget_exhausted / step_cap / none | budget_exhausted % | step_cap % |
|---|---|---|---|---|---|---|---|---|---|
| ep1 | B0 | 211.8 | 2410 | 0.0 | 0.0 | 0.00 | 0 | 0 / 0 / 0 | 0.0 | 0.0 |
| ep1 | B50_sup | 238.3 | 3090 | 124.2 | 30.4 | 1.00 | 0 | 20 / 33 / 37 | 22.2 | 36.7 |
| ep1 | B50_nosup | 287.1 | 3520 | 234.7 | 20.5 | 1.00 | 0 | 14 / 11 / 65 | 15.6 | 12.2 |
| ep5 | B0 | 141.0 | 1586 | 0.0 | 0.0 | 0.00 | 0 | 0 / 0 / 0 | 0.0 | 0.0 |
| ep5 | B50_sup | 170.9 | 2328 | 90.3 | 35.7 | 1.00 | 0 | 28 / 44 / 18 | 31.1 | 48.9 |
| ep5 | B50_nosup | 165.5 | 2090 | 160.9 | 21.8 | 1.00 | 0 | 12 / 13 / 65 | 13.3 | 14.4 |

## End-reason counts

- ep1/B0: end counts {"eos": 87, "length": 3}
- ep1/B50_sup: end counts {"eos": 85, "length": 4, "max_bricks": 1}
- ep1/B50_nosup: end counts {"eos": 81, "max_bricks": 7, "length": 2}
- ep5/B0: end counts {"eos": 90}
- ep5/B50_sup: end counts {"eos": 90}
- ep5/B50_nosup: end counts {"eos": 87, "max_bricks": 3}

## Cost

- brickexp-abl-run1: 14 generation runs, 76.0 GPU-min (sum of per-run gpu_seconds), 91.7 wall-min inside those runs
- brickexp-abl-s1b: 4 generation runs, 28.6 GPU-min (sum of per-run gpu_seconds), 34.0 wall-min inside those runs
- brickexp-abl-s2: 6 generation runs, 44.2 GPU-min (sum of per-run gpu_seconds), 51.6 wall-min inside those runs
- generated tokens: 1352063; mean 2504 per output (109307 bricks total)
- Gurobi: 540 solves, 0.24 single-threaded CPU-hours, max 160.5s

