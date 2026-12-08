## 1. OpenCLIP calibration (M1 judge slice, prompt-grouped 5-fold CV; target = both judges correct)
n=240 (positives 47); balanced acc 0.829, sensitivity 0.766, specificity 0.891
per-cell |predicted − judged recognition|: ep1/B0 0.100, ep1/B1 0.067, ep1/B10 0.100, ep1/B50 0.033, ep5/B0 0.100, ep5/B1 0.033, ep5/B10 0.000, ep5/B50 0.033
**Decision: PASS — OpenCLIP full-matrix proxy is the main quantitative analysis**
full-matrix margin threshold (fitted on all slice items): -0.0062

## 2. Paired transition matrices

**Semantic source: clip** (all M1 pairs)
### ep1: B=0 → B=50  (rows = from, cols = to; state = (physically valid, semantically correct); n=270 pairs)
| from \ to | 00 | 01 | 10 | 11 |
|---|---|---|---|---|
| 00 | 90 | 11 | 81 | 7 |
| 01 | 7 | 20 | 24 | 1 |
| 10 | 7 | 5 | 14 | 2 |
| 11 | 0 | 0 | 1 | 0 |
- V gained (0x→1x): 113 (0.419 [0.359,0.478])
- V lost (1x→0x): 12 (0.044 [0.022,0.070])
- S gained (x0→x1): 25 (0.093 [0.059,0.126])
- S lost (x1→x0): 32 (0.119 [0.074,0.167])
- joint gained (→11 from non-11): 10 (0.037 [0.019,0.059])
- joint lost (11→non-11): 1 (0.004 [0.000,0.011])
### ep5: B=0 → B=50  (rows = from, cols = to; state = (physically valid, semantically correct); n=270 pairs)
| from \ to | 00 | 01 | 10 | 11 |
|---|---|---|---|---|
| 00 | 58 | 29 | 44 | 10 |
| 01 | 27 | 58 | 19 | 7 |
| 10 | 2 | 2 | 10 | 0 |
| 11 | 1 | 1 | 2 | 0 |
- V gained (0x→1x): 80 (0.296 [0.233,0.363])
- V lost (1x→0x): 6 (0.022 [0.007,0.041])
- S gained (x0→x1): 41 (0.152 [0.107,0.200])
- S lost (x1→x0): 49 (0.181 [0.133,0.237])
- joint gained (→11 from non-11): 17 (0.063 [0.033,0.096])
- joint lost (11→non-11): 4 (0.015 [0.004,0.030])
### B=0: ep1 → ep5  (rows = from, cols = to; state = (physically valid, semantically correct); n=270 pairs)
| from \ to | 00 | 01 | 10 | 11 |
|---|---|---|---|---|
| 00 | 119 | 54 | 12 | 4 |
| 01 | 12 | 39 | 1 | 0 |
| 10 | 10 | 17 | 1 | 0 |
| 11 | 0 | 1 | 0 | 0 |
- V gained (0x→1x): 17 (0.063 [0.033,0.100])
- V lost (1x→0x): 28 (0.104 [0.067,0.144])
- S gained (x0→x1): 75 (0.278 [0.219,0.337])
- S lost (x1→x0): 13 (0.048 [0.026,0.078])
- joint gained (→11 from non-11): 4 (0.015 [0.004,0.030])
- joint lost (11→non-11): 1 (0.004 [0.000,0.011])
### B=50: ep1 → ep5  (rows = from, cols = to; state = (physically valid, semantically correct); n=270 pairs)
| from \ to | 00 | 01 | 10 | 11 |
|---|---|---|---|---|
| 00 | 46 | 26 | 25 | 7 |
| 01 | 5 | 24 | 4 | 3 |
| 10 | 34 | 37 | 43 | 6 |
| 11 | 3 | 3 | 3 | 1 |
- V gained (0x→1x): 39 (0.144 [0.104,0.193])
- V lost (1x→0x): 77 (0.285 [0.233,0.337])
- S gained (x0→x1): 76 (0.281 [0.219,0.344])
- S lost (x1→x0): 15 (0.056 [0.030,0.085])
- joint gained (→11 from non-11): 16 (0.059 [0.033,0.093])
- joint lost (11→non-11): 9 (0.033 [0.015,0.056])

**Semantic source: both** (judged pairs only: VLM30 × seed 0)
### ep1: B=0 → B=50  (rows = from, cols = to; state = (physically valid, semantically correct); n=30 pairs)
| from \ to | 00 | 01 | 10 | 11 |
|---|---|---|---|---|
| 00 | 10 | 2 | 12 | 2 |
| 01 | 1 | 1 | 0 | 0 |
| 10 | 0 | 0 | 1 | 0 |
| 11 | 0 | 0 | 1 | 0 |
- V gained (0x→1x): 14 (0.467 [0.300,0.633])
- V lost (1x→0x): 0 (0.000 [0.000,0.000])
- S gained (x0→x1): 4 (0.133 [0.033,0.267])
- S lost (x1→x0): 2 (0.067 [0.000,0.167])
- joint gained (→11 from non-11): 2 (0.067 [0.000,0.167])
- joint lost (11→non-11): 1 (0.033 [0.000,0.100])
### ep5: B=0 → B=50  (rows = from, cols = to; state = (physically valid, semantically correct); n=30 pairs)
| from \ to | 00 | 01 | 10 | 11 |
|---|---|---|---|---|
| 00 | 11 | 2 | 8 | 2 |
| 01 | 1 | 4 | 1 | 0 |
| 10 | 0 | 0 | 1 | 0 |
| 11 | 0 | 0 | 0 | 0 |
- V gained (0x→1x): 11 (0.367 [0.200,0.533])
- V lost (1x→0x): 0 (0.000 [0.000,0.000])
- S gained (x0→x1): 4 (0.133 [0.033,0.267])
- S lost (x1→x0): 2 (0.067 [0.000,0.167])
- joint gained (→11 from non-11): 2 (0.067 [0.000,0.167])
- joint lost (11→non-11): 0 (0.000 [0.000,0.000])
### B=0: ep1 → ep5  (rows = from, cols = to; state = (physically valid, semantically correct); n=30 pairs)
| from \ to | 00 | 01 | 10 | 11 |
|---|---|---|---|---|
| 00 | 21 | 4 | 1 | 0 |
| 01 | 1 | 1 | 0 | 0 |
| 10 | 1 | 0 | 0 | 0 |
| 11 | 0 | 1 | 0 | 0 |
- V gained (0x→1x): 1 (0.033 [0.000,0.100])
- V lost (1x→0x): 2 (0.067 [0.000,0.167])
- S gained (x0→x1): 4 (0.133 [0.033,0.267])
- S lost (x1→x0): 1 (0.033 [0.000,0.100])
- joint gained (→11 from non-11): 0 (0.000 [0.000,0.000])
- joint lost (11→non-11): 1 (0.033 [0.000,0.100])
### B=50: ep1 → ep5  (rows = from, cols = to; state = (physically valid, semantically correct); n=30 pairs)
| from \ to | 00 | 01 | 10 | 11 |
|---|---|---|---|---|
| 00 | 3 | 1 | 6 | 1 |
| 01 | 1 | 2 | 0 | 0 |
| 10 | 7 | 2 | 4 | 1 |
| 11 | 1 | 1 | 0 | 0 |
- V gained (0x→1x): 7 (0.233 [0.100,0.400])
- V lost (1x→0x): 11 (0.367 [0.200,0.533])
- S gained (x0→x1): 5 (0.167 [0.033,0.300])
- S lost (x1→x0): 2 (0.067 [0.000,0.167])
- joint gained (→11 from non-11): 2 (0.067 [0.000,0.167])
- joint lost (11→non-11): 2 (0.067 [0.000,0.167])

## 3. Correction coverage (descriptive; endogenous to generation)
| ckpt | B | stop reason: budget_exhausted / step_cap / none(EOS under correction) | corrected bricks, median | share of structure corrected, median |
|---|---|---|---|---|
| ep1 | 1 | 247 / 0 / 23 | 16.0 | 0.13 |
| ep1 | 10 | 181 / 0 / 89 | 44.0 | 0.53 |
| ep1 | 50 | 35 / 90 / 145 | 71.5 | 1.00 |
| ep5 | 1 | 259 / 0 / 11 | 18.0 | 0.21 |
| ep5 | 10 | 219 / 0 / 51 | 33.0 | 0.36 |
| ep5 | 50 | 50 / 134 / 86 | 40.0 | 0.50 |

## 4. Anchors (same render + judges)
- anchor: n=10; j1 7/10, j2 5/10, both 4/10