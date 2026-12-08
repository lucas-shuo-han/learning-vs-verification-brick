"""Lightweight end-to-end reproduction script (Level A & Level B).

Verifies all 14 numerical claims from frozen artifacts, regenerates Figs. 1-6,
and compiles paper/v5/main.tex if `tectonic` is available on PATH.

Run from repository root:
    python scripts/reproduce_lite.py
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(cmd: list[str], cwd: Path = ROOT) -> None:
    print(f"[reproduce-lite] Running: {' '.join(cmd)} (cwd={cwd})")
    res = subprocess.run(cmd, cwd=cwd)
    if res.returncode != 0:
        sys.exit(res.returncode)


def main() -> None:
    run([sys.executable, "paper/v5/check_numbers.py"])
    run([sys.executable, "paper/v5/make_figs_v5.py"])

    tectonic = shutil.which("tectonic")
    if tectonic:
        run([tectonic, "-X", "compile", "main.tex"], cwd=ROOT / "paper" / "v5")
    else:
        print("[reproduce-lite] `tectonic` not found on PATH; skipping PDF compilation.")

    print("[reproduce-lite] Done. Verified CLAIM_LEDGER.tsv and regenerated paper/v5/figs/.")


if __name__ == "__main__":
    main()
