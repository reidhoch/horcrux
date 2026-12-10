"""Tests for publishing Cargo versions from release tags."""

from pathlib import Path

import pytest

from scripts.set_release_version import set_release_version


def _write_cargo_project(tmp_path: Path, lock_version: str = "1.3.2") -> Path:
    manifest_path = tmp_path / "Cargo.toml"
    manifest_path.write_text(
        '[package]\nname = "horcrux"\nversion = "1.3.2"\n',
        encoding="utf-8",
    )
    (tmp_path / "Cargo.lock").write_text(
        'version = 4\n\n[[package]]\nname = "horcrux"\n'
        f'version = "{lock_version}"\ndependencies = ["pyo3"]\n',
        encoding="utf-8",
    )
    return manifest_path


def test_release_tag_updates_cargo_manifest_and_lock(tmp_path: Path) -> None:
    manifest_path = _write_cargo_project(tmp_path)

    result = set_release_version("v1.3.3", manifest_path)

    assert result == "1.3.3"
    assert 'version = "1.3.3"' in manifest_path.read_text(encoding="utf-8")
    lock_text = (tmp_path / "Cargo.lock").read_text(encoding="utf-8")
    assert 'version = "1.3.3"' in lock_text


def test_release_tag_must_be_stable_semver_without_mutating_files(
    tmp_path: Path,
) -> None:
    manifest_path = _write_cargo_project(tmp_path)
    original_manifest = manifest_path.read_text(encoding="utf-8")
    lock_path = tmp_path / "Cargo.lock"
    original_lock = lock_path.read_text(encoding="utf-8")

    with pytest.raises(ValueError, match="vMAJOR.MINOR.PATCH"):
        set_release_version("release-1.3.3", manifest_path)

    assert manifest_path.read_text(encoding="utf-8") == original_manifest
    assert lock_path.read_text(encoding="utf-8") == original_lock


def test_release_version_rejects_manifest_lock_mismatch(tmp_path: Path) -> None:
    manifest_path = _write_cargo_project(tmp_path, lock_version="1.3.1")

    with pytest.raises(ValueError, match="Cargo.lock does not match Cargo.toml"):
        set_release_version("v1.3.3", manifest_path)
