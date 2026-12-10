"""Tests for default and opt-in timing-test selection."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def collect(*args: str) -> str:
    """Return pytest's collection output for arguments run from the repo root."""
    return subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", *args],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout


def test_default_collection_excludes_timing_diagnostics() -> None:
    output = collect(
        "tests/test_constant_time_ops.py",
        "tests/test_enhanced_timing.py",
    )

    assert "TestConstantTimeOperations" not in output
    assert "TestGF256ConstantTime" not in output
    assert "TestEnhancedConstantTimeTiming" not in output
    assert "TestTimingAttackResistance" not in output


def test_timing_marker_selects_only_diagnostics() -> None:
    output = collect(
        "-m",
        "timing",
        "tests/test_constant_time_ops.py",
        "tests/test_enhanced_timing.py",
    )

    assert "TestConstantTimeOperations" in output
    assert "TestGF256ConstantTime" in output
    assert "TestEnhancedConstantTimeTiming" in output
    assert "TestTimingAttackResistance" in output
    assert "test_no_early_termination_on_zero" in output
    assert "test_no_conditional_branching_on_secret_bits" in output
    assert "TestTimingDocumentation" not in output
    assert "TestStatisticalTimingAnalysis" not in output


def test_default_collection_keeps_deterministic_checks() -> None:
    output = collect(
        "tests/test_constant_time_ops.py",
        "tests/test_enhanced_timing.py",
    )

    assert "TestTimingDocumentation" in output
    assert "TestStatisticalTimingAnalysis" in output


def test_default_collection_keeps_unrelated_slow_test() -> None:
    output = collect("tests/test_shamir.py::test_split_accepts_max_secret_size")

    assert "test_split_accepts_max_secret_size" in output


def test_ci_excludes_timing_diagnostics() -> None:
    workflow = (ROOT / ".github/workflows/ci.yaml").read_text()

    assert '-m "not slow and not benchmark and not timing"' in workflow


def test_readme_explicit_filters_keep_timing_opt_in() -> None:
    readme = (ROOT / "README.md").read_text()
    assert 'uv run pytest -n auto -m "not slow and not timing"' in readme
    assert 'uv run pytest -m "not benchmark and not timing"' in readme
    assert 'uv run pytest -m "slow and not timing" -v' in readme
    assert "uv run pytest -m timing -v" in readme


def test_remaining_explicit_pytest_selectors_exclude_timing() -> None:
    marker = "not slow and not benchmark and not timing"
    codecov = (ROOT / ".github/workflows/codecov.yml").read_text()
    tox = (ROOT / "tox.ini").read_text()
    pyproject = (ROOT / "pyproject.toml").read_text()
    mutmut_filter = f'pytest_add_cli_args_test_selection = ["-m", "{marker}"]'

    assert f'-m "{marker}"' in codecov
    assert f'-m "{marker}"' in tox
    assert mutmut_filter in pyproject
