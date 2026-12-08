# R2' as a diagnostic ledger (2026-11-29)

R2' never rejects a candidate at step level.  A structure is rejected only if an obligation is
still open at the end -- and in that case the brick has no below *and* no above neighbour, which
is exactly R3's `brick_floats`.  The ledger is therefore a *record*, not a new hard rule, and it
cannot reject anything R3 accepts.

## 1. Ledger behaviour (structures; output groups aggregate the 3 seeds)

| corpus | structures | z-non-monotone | R2 rejects | R2' rejects | obligations opened | discharged | still open |
|---|---|---|---|---|---|---|---|
| E1-train | 3789 | 0 | 3260 | 0 | 34197 | 34197 | 0 |
| eval90 | 90 | 0 | 76 | 0 | 864 | 864 | 0 |
| final42 | 42 | 0 | 33 | 0 | 353 | 353 | 0 |
| outputs ep1 B=0 | 270 | 0 | 232 | 210 | 8990 | 4546 | 4444 |
| outputs ep1 B=1 | 270 | 0 | 227 | 207 | 6227 | 3372 | 2855 |
| outputs ep1 B=10 | 270 | 1 | 175 | 160 | 5701 | 2808 | 2893 |
| outputs ep1 B=50 | 270 | 1 | 118 | 109 | 3101 | 1633 | 1468 |
| outputs ep5 B=0 | 396 | 0 | 370 | 319 | 7948 | 4790 | 3158 |
| outputs ep5 B=1 | 270 | 0 | 243 | 197 | 4101 | 2471 | 1630 |
| outputs ep5 B=10 | 270 | 0 | 212 | 172 | 3578 | 2176 | 1402 |
| outputs ep5 B=50 | 396 | 1 | 269 | 231 | 5173 | 3265 | 1908 |
| p4_val30 | 30 | 0 | 25 | 0 | 301 | 301 | 0 |

## 2. The four counterexample families

| corpus | non-z-monotone structures | bricks supported from below only by a LATER brick | max hanging chain | isolated floating components |
|---|---|---|---|---|
| E1-train | 0 | 0 | 1 | 0 |
| eval90 | 0 | 0 | 1 | 0 |
| final42 | 0 | 0 | 1 | 0 |
| outputs ep1 B=0 | 0 | 0 | 1 | 560 |
| outputs ep1 B=1 | 0 | 0 | 1 | 347 |
| outputs ep1 B=10 | 1 | 0 | 1 | 354 |
| outputs ep1 B=50 | 1 | 28 | 1 | 145 |
| outputs ep5 B=0 | 0 | 0 | 1 | 283 |
| outputs ep5 B=1 | 0 | 0 | 1 | 99 |
| outputs ep5 B=10 | 0 | 0 | 1 | 65 |
| outputs ep5 B=50 | 1 | 0 | 1 | 119 |
| p4_val30 | 0 | 0 | 1 | 0 |

What each family shows:

- **non-z-monotone** serialisation does occur in the frozen model outputs, so the ledger must not
  assume the sequence is sorted by z.  It does not: it only inspects the cells already placed.
- **later below support** is the pure serialisation artefact: the brick is fine in the final
  structure and R2 rejects it only because its supporting brick comes later in the text.  It is
  absent from the references and appears only in a few output files.
- **hanging chains** have depth 1 in every corpus here: the discharging brick always rests on the
  hanging brick (mutual support), it never hangs itself.  The implementation handles the general
  case regardless; `chain_depth` is written recursively for that reason.
- **isolated floating components** occur only in model outputs, never in the references, and R3
  rejects every one.  R2' also rejects them (an obligation that is never covered from above stays
  open), so the ledger agrees with R3 on this family.

## 3. Would R2' change a generation decision?

| corpus | candidate decisions blocked by R2 | R2' accepts them | structures where R2 and R2' differ | of those, R5-unstable | of those, R5-stable |
|---|---|---|---|---|---|
| E1-train | 34197 | 34197 | 3260 | 0 | 3260 |
| eval90 | 864 | 864 | 76 | 0 | 76 |
| final42 | 353 | 353 | 33 | 0 | 33 |
| outputs ep1 B=0 | 8990 | 8990 | 22 | 21 | 1 |
| outputs ep1 B=1 | 6227 | 6227 | 20 | 20 | 0 |
| outputs ep1 B=10 | 5701 | 5701 | 15 | 13 | 2 |
| outputs ep1 B=50 | 3101 | 3101 | 9 | 8 | 1 |
| outputs ep5 B=0 | 7948 | 7948 | 51 | 42 | 9 |
| outputs ep5 B=1 | 4101 | 4101 | 46 | 36 | 10 |
| outputs ep5 B=10 | 3578 | 3578 | 40 | 23 | 17 |
| outputs ep5 B=50 | 5173 | 5173 | 38 | 26 | 12 |
| p4_val30 | 301 | 301 | 25 | 0 | 25 |

R2' is not a free lunch: it converts a step-level rejection into a bet that the brick will be
covered from above later.  In the reference data that bet always wins (no structure is lost).
In the model outputs it changes the accepted set of most structures, and the last two columns
show how many of those changed structures are nonetheless physically valid under R5.

Conclusion: R2' *does* change generation decisions, so promoting it to the step rule would need
its own generation arm.  It is not promoted in this stage; the B=50 'R2 removed' arm of the
ablation is its maximally permissive bound.

