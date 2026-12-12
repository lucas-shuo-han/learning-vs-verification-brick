"""Offline installation checks using small local archives."""

import importlib.util
import zipfile
from pathlib import Path

import pytest

_SOURCE = Path(__file__).resolve().parents[3] / "scripts/setup_ldraw.py"
_SPEC = importlib.util.spec_from_file_location("ldraw_setup", _SOURCE)
assert _SPEC is not None and _SPEC.loader is not None
_MODULE = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MODULE)


def make_archive(path, *, unsafe=False):
    with zipfile.ZipFile(path, "w") as archive:
        for name in ("LDConfig.ldr", "parts/3001.dat", "p/stud.dat"):
            archive.writestr(f"ldraw/{name}", "0 test fixture\n")
        if unsafe:
            archive.writestr("../outside.txt", "outside")
    return path


def test_installs_nested_archive_and_reuses_existing_library(tmp_path):
    archive = make_archive(tmp_path / "complete.zip")
    target = tmp_path / "installed"
    assert _MODULE.install_library(target, archive) == target.resolve()
    assert (target / "parts/3001.dat").is_file()
    # A second call must not need a network request or modify the installation.
    assert _MODULE.install_library(target) == target.resolve()


def test_rejects_archive_with_path_traversal(tmp_path):
    archive = make_archive(tmp_path / "unsafe.zip", unsafe=True)
    with pytest.raises(ValueError, match="Unsafe"):
        _MODULE.install_library(tmp_path / "installed", archive)
    assert not (tmp_path / "outside.txt").exists()


def test_rejects_incomplete_library_without_installing_it(tmp_path):
    archive = tmp_path / "incomplete.zip"
    with zipfile.ZipFile(archive, "w") as zipped:
        zipped.writestr("ldraw/LDConfig.ldr", "0 colors")
    target = tmp_path / "installed"
    with pytest.raises(ValueError, match="complete"):
        _MODULE.install_library(target, archive)
    assert not target.exists()
