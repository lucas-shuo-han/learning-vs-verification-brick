"""Verify the published file manifest and optional external raw archives."""

import argparse
import hashlib
import json
from pathlib import Path


def sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path, default=Path(__file__).resolve().parents[1]
    )
    parser.add_argument("--archive-dir", type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    manifest = json.loads(
        (root / "repository_manifest.json").read_text(encoding="utf-8")
    )
    for row in manifest["files"]:
        f = root / row["path"]
        assert f.is_file(), f
        assert f.stat().st_size == row["bytes"] and sha(f) == row["sha256"], f
    print("Verified repository payload:", len(manifest["files"]), "files")
    if args.archive_dir:
        archives = json.loads(
            (root / "archive_manifest.json").read_text(encoding="utf-8")
        )
        for row in archives["archives"]:
            f = args.archive_dir / row["file"]
            assert sha(f) == row["sha256"], f
        print("Verified raw archive SHA256:", len(archives["archives"]), "ZIP files")


if __name__ == "__main__":
    main()
