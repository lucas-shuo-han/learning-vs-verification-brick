## 1. OpenCLIP calibration (M1 judge slice, prompt-grouped 5-fold CV; target = both judges correct)
n=240 (positives 47); balanced acc 0.829, sensitivity 0.766, specificity 0.891
per-cell |predicted − judged recognition|: ep1/B0 0.100, ep1/B1 0.067, ep1/B10 0.100, ep1/B50 0.033, ep5/B0 0.100, ep5/B1 0.033, ep5/B10 0.000, ep5/B50 0.033
**Decision: PASS — OpenCLIP full-matrix proxy is the main quantitative analysis**
full-matrix margin threshold (fitted on all slice items): -0.0062