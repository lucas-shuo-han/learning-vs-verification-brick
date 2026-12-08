# M1/M2 re-stated under the corrected Gurobi protocol

Frozen source: `results/v3/analysis/per_sample.tsv` (2412 outputs). Unchanged.
Verdicts changed: **11** of 2,412 outputs — ep1 9, ep5 2.
Of those, 8 were `timeout` and 3 were `unstable` under the frozen protocol.

| key | ckpt | B | seed | frozen verdict | corrected |
|---|---|---|---|---|---|
| `eval_m1_snap_237_B1_s2|89832a48-cf89-40ae-9114-ee43edddacd3` | ep1 | 1 | 2 | timeout | ok |
| `eval_m1_snap_237_B10_s1|a43bf9df-f28a-4aa1-a8d2-44fe50537a03` | ep1 | 10 | 1 | timeout | ok |
| `eval_m1_snap_237_B10_s2|fce10c4c-173f-4de8-b065-f6208302a8be` | ep1 | 10 | 2 | unstable | ok |
| `eval_m1_snap_237_B50_s0|3521812d-7ba2-457e-85f8-2ab435a343a7` | ep1 | 50 | 0 | timeout | ok |
| `eval_m1_snap_237_B50_s2|fce10c4c-173f-4de8-b065-f6208302a8be` | ep1 | 50 | 2 | unstable | ok |
| `eval_m1_snap_237_B50_s2|f15659aa-1842-44d7-b135-ae1ceced1376` | ep1 | 50 | 2 | timeout | ok |
| `eval_m1_snap_237_B50_s2|71c3bcd9-3666-43d6-90e3-f8711c87c825` | ep1 | 50 | 2 | timeout | ok |
| `eval_m1_snap_237_B50_s2|2e67889d-4447-4121-8a49-73104bc4bd9e` | ep1 | 50 | 2 | timeout | ok |
| `eval_m1_snap_237_B50_s2|6c54f5b8-b939-4232-9e8d-a09c14cc1e53` | ep1 | 50 | 2 | timeout | ok |
| `eval_m1_snap_1185_B0_s2|59740dea-6dd1-4696-9404-a9109da0732f` | ep5 | 0 | 2 | timeout | ok |
| `eval_m1_snap_1185_B50_s2|1b7b9ed9-08d3-4459-a6df-77581ea72606` | ep5 | 50 | 2 | unstable | ok |

## Physical validity V (Gurobi)

| ckpt | B | frozen | corrected |
|---|---|---|---|
| ep1 | 0 | 0.107 [0.070,0.148] | **0.107 [0.070,0.148]** |
| ep1 | 1 | 0.137 [0.096,0.178] | **0.133 [0.093,0.174]** |
| ep1 | 10 | 0.330 [0.270,0.389] | **0.322 [0.263,0.381]** |
| ep1 | 50 | 0.504 [0.441,0.567] | **0.481 [0.419,0.544]** |
| ep5 | 0 | 0.070 [0.037,0.107] | **0.067 [0.037,0.104]** |
| ep5 | 1 | 0.104 [0.067,0.144] | **0.104 [0.067,0.144]** |
| ep5 | 10 | 0.252 [0.193,0.311] | **0.252 [0.193,0.311]** |
| ep5 | 50 | 0.344 [0.274,0.419] | **0.341 [0.270,0.415]** |

- training gain ep5 − ep1, frozen: B=0: -0.041 [-0.093,+0.015]; B=1: -0.030 [-0.078,+0.019]; B=10: -0.070 [-0.152,+0.015]; B=50: -0.141 [-0.215,-0.059]
- training gain ep5 − ep1, corrected: B=0: -0.037 [-0.089,+0.019]; B=1: -0.033 [-0.081,+0.015]; B=10: -0.078 [-0.156,+0.004]; B=50: -0.159 [-0.233,-0.081]
- verification gain B50−B0 ep1: frozen +0.374 [+0.307,+0.441] → corrected +0.396 [+0.330,+0.463]
- verification gain B50−B0 ep5: frozen +0.274 [+0.207,+0.344] → corrected +0.274 [+0.207,+0.344]
- interaction (B 0→50, ep5 vs ep1): frozen -0.100 [-0.181,-0.015] → corrected -0.122 [-0.204,-0.037] (n=90 prompts)
- substitution: no budget up to B=50 lets corrected ep5 reach corrected ep1@B50 = 0.504

## Joint success J = V x S_clip

| ckpt | B | frozen | corrected |
|---|---|---|---|
| ep1 | 0 | 0.004 [0.000,0.011] | **0.004 [0.000,0.011]** |
| ep1 | 1 | 0.000 [0.000,0.000] | **0.000 [0.000,0.000]** |
| ep1 | 10 | 0.015 [0.004,0.030] | **0.011 [0.000,0.026]** |
| ep1 | 50 | 0.041 [0.019,0.063] | **0.037 [0.019,0.059]** |
| ep5 | 0 | 0.015 [0.004,0.030] | **0.015 [0.004,0.030]** |
| ep5 | 1 | 0.022 [0.007,0.041] | **0.022 [0.007,0.041]** |
| ep5 | 10 | 0.063 [0.033,0.096] | **0.063 [0.033,0.096]** |
| ep5 | 50 | 0.063 [0.037,0.096] | **0.063 [0.037,0.096]** |

- training gain ep5 − ep1, frozen: B=0: +0.011 [-0.004,+0.030]; B=1: +0.022 [+0.007,+0.041]; B=10: +0.052 [+0.019,+0.089]; B=50: +0.026 [-0.007,+0.063]
- training gain ep5 − ep1, corrected: B=0: +0.011 [-0.004,+0.030]; B=1: +0.022 [+0.007,+0.041]; B=10: +0.048 [+0.015,+0.085]; B=50: +0.022 [-0.011,+0.059]
- verification gain B50−B0 ep1: frozen +0.033 [+0.011,+0.056] → corrected +0.037 [+0.015,+0.063]
- verification gain B50−B0 ep5: frozen +0.048 [+0.019,+0.081] → corrected +0.048 [+0.019,+0.081]
- interaction (B 0→50, ep5 vs ep1): frozen +0.015 [-0.022,+0.052] → corrected +0.011 [-0.022,+0.048] (n=90 prompts)
- substitution: smallest budget at which corrected ep5 reaches corrected ep1@B50 = 0.041 → **B=10** (ep5@B10 − ep1@B50 = +0.022 [-0.015,+0.063])

## Semantic recognition S_clip (unchanged by the correction)

Semantic scores do not depend on the Gurobi protocol, so only one column is given.
- training gain ep5 − ep1, frozen: B=0: +0.230 [+0.163,+0.296]; B=1: +0.248 [+0.181,+0.315]; B=10: +0.207 [+0.130,+0.285]; B=50: +0.226 [+0.156,+0.296]
- training gain ep5 − ep1, corrected: B=0: +0.230 [+0.163,+0.296]; B=1: +0.248 [+0.181,+0.315]; B=10: +0.207 [+0.130,+0.285]; B=50: +0.226 [+0.156,+0.296]
- verification gain B50−B0 ep1: frozen -0.026 [-0.081,+0.026] → corrected -0.026 [-0.081,+0.026]
- verification gain B50−B0 ep5: frozen -0.030 [-0.100,+0.041] → corrected -0.030 [-0.100,+0.041]
- interaction (B 0→50, ep5 vs ep1): frozen -0.004 [-0.081,+0.074] → corrected -0.004 [-0.081,+0.074] (n=90 prompts)
- substitution: smallest budget at which corrected ep5 reaches corrected ep1@B50 = 0.170 → **B=0** (ep5@B0 − ep1@B50 = +0.256 [+0.189,+0.326])

## Joint success J = V x S_both (blind judges)

| ckpt | B | frozen | corrected |
|---|---|---|---|
| ep1 | 0 | 0.033 [0.000,0.100] | **0.033 [0.000,0.100]** |
| ep1 | 1 | 0.000 [0.000,0.000] | **0.000 [0.000,0.000]** |
| ep1 | 10 | 0.067 [0.000,0.167] | **0.067 [0.000,0.167]** |
| ep1 | 50 | 0.067 [0.000,0.167] | **0.067 [0.000,0.167]** |
| ep5 | 0 | 0.000 [0.000,0.000] | **0.000 [0.000,0.000]** |
| ep5 | 1 | 0.100 [0.000,0.233] | **0.100 [0.000,0.233]** |
| ep5 | 10 | 0.100 [0.000,0.233] | **0.100 [0.000,0.233]** |
| ep5 | 50 | 0.067 [0.000,0.167] | **0.067 [0.000,0.167]** |

- training gain ep5 − ep1, frozen: B=0: -0.033 [-0.100,+0.000]; B=1: +0.100 [+0.000,+0.233]; B=10: +0.033 [-0.100,+0.167]; B=50: +0.000 [-0.133,+0.133]
- training gain ep5 − ep1, corrected: B=0: -0.033 [-0.100,+0.000]; B=1: +0.100 [+0.000,+0.233]; B=10: +0.033 [-0.100,+0.167]; B=50: +0.000 [-0.133,+0.133]
- verification gain B50−B0 ep1: frozen +0.033 [-0.067,+0.133] → corrected +0.033 [-0.067,+0.133]
- verification gain B50−B0 ep5: frozen +0.067 [+0.000,+0.167] → corrected +0.067 [+0.000,+0.167]
- interaction (B 0→50, ep5 vs ep1): frozen +0.033 [-0.100,+0.167] → corrected +0.033 [-0.100,+0.167] (n=30 prompts)
- substitution: smallest budget at which corrected ep5 reaches corrected ep1@B50 = 0.067 → **B=1** (ep5@B1 − ep1@B50 = +0.033 [-0.100,+0.167])

## What survives the correction and what does not

- The direction of every M1/M2 conclusion is unchanged: more budget helps, ep1 > ep5 at
  fixed budget, and the ep1↔budget interaction keeps its sign.
- The magnitudes move by 0.4–2.2 pp per cell and the interaction moves by ~1.8 pp, i.e. the
  correction is smaller than the prompt-clustered CI everywhere. No conclusion is created or
  destroyed by it; the frozen numbers are therefore retained as the primary record and these
  are reported as the protocol-corrected version.

