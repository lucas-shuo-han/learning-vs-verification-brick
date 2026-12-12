"""Restore selected archives safely. No overwriting different existing files."""

import argparse
import hashlib
import json
import shutil
import zipfile
from pathlib import Path


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--kind",
        choices=["all", "generation", "evaluation", "validation", "sdk"],
        default="all",
    )
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    manifest = json.loads((root / "archive_manifest.json").read_text(encoding="utf-8"))
    target = args.output.resolve()
    target.mkdir(parents=True, exist_ok=True)
    restored = 0
    for row in manifest["archives"]:
        if row["kind"] == "images":
            continue  # Standalone display ZIP has its own pair/condition layout.
        if args.kind != "all" and row["kind"] != args.kind:
            continue
        archive = args.archive_dir / row["file"]
        assert sha(archive) == row["sha256"], archive
        with zipfile.ZipFile(archive) as z:
            for member in z.infolist():
                if member.is_dir():
                    continue
                destination = (target / member.filename).resolve()
                assert destination.is_relative_to(target), member.filename
                destination.parent.mkdir(parents=True, exist_ok=True)
                if destination.exists():
                    with z.open(member) as src:
                        h = hashlib.sha256()
                        for block in iter(lambda: src.read(1024 * 1024), b""):
                            h.update(block)
                    if sha(destination) != h.hexdigest():
                        raise FileExistsError(destination)
                    continue
                with z.open(member) as src, destination.open("wb") as out:
                    shutil.copyfileobj(src, out)
                restored += 1
        print("Restored", row["file"], flush=True)
    print("New files:", restored)


if __name__ == "__main__":
    main()
