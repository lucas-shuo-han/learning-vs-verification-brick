"""Rule-ablation variant of brickexp.brick_reject: identical loop, below-support rule switchable.

Why this file exists
--------------------
`brickexp.brick_reject` couples the step-level below-support rule (the audit's **R2**) to the arm
name: `SUP = a.arm in ("r8s", "r32s", "r32t", "budget")`.  The rule ablation needs the *same*
generation loop (`--arm budget --budget 50`, same `R=32` per-step tries, same 4096-check cap, same
per-request seed derivation, same temperature, same EOS/"\\n" stop handling) with R2 switched off.

Rather than edit the frozen harness, this module patches the module-level `local_check` symbol and
delegates to the unmodified `brick_reject.main()`.  `main()` looks `local_check` up in its own
module globals at call time, so the patch takes effect without touching the file.

The only behavioural difference is that the `support=True` arm of `local_check` is never taken:
format / allowed-dimension / in-grid / collision (i.e. R1) are untouched.

Usage (the extra flags are consumed here, everything else is forwarded verbatim)
    python -m brickexp.brick_reject_ablate --model M --arm budget --budget 50 \
        --eval_jsonl data/splits/p4_val30.jsonl --out_dir /out --tag mytag --seed 0 --no_support
    python -m brickexp.brick_reject_ablate ... --with_support      # explicit no-op reference arm
"""
from __future__ import annotations

import sys

from . import brick_reject as br

_ORIG_LOCAL_CHECK = br.local_check
_FLAG_OFF = "--no_support"
_FLAG_ON = "--with_support"


def _patched(line, occ, support=False):
    # R1 unchanged; the below-support test is never applied, whether or not the arm asked for it.
    return _ORIG_LOCAL_CHECK(line, occ, False)


def main():
    args = sys.argv[1:]
    if _FLAG_OFF in args and _FLAG_ON in args:
        raise SystemExit("pass at most one of --no_support / --with_support")
    if _FLAG_OFF in args:
        br.local_check = _patched
        args = [a for a in args if a != _FLAG_OFF]
    elif _FLAG_ON in args:
        args = [a for a in args if a != _FLAG_ON]
    sys.argv = [sys.argv[0]] + args
    br.main()


if __name__ == "__main__":
    main()
