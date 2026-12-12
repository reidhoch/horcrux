# Testing Guide

This document covers testing standards, organization, and specialized testing for the Horcrux library.

## Testing Standards

- **Atomic tests**: Every test is self-contained and tests a single functionality
- **Parameterization**: Use `@pytest.mark.parametrize` for multiple examples of the same functionality
- **Separation**: Use separate test functions for different functionality pieces
- **Imports**: ALWAYS put imports at the top of the file, never in the test body
- **Run pytest**: ALWAYS run pytest after significant changes
- **Explicit byte literals**: Use `b"Hello, World!"` not string encodings
- **Unicode testing**: Use actual multi-language strings in tests
- **Threshold variations**: Test 2-of-3, 3-of-5, 4-of-7, etc.
- **Part selection**: Test exact threshold, threshold+1, random subsets

## Running Tests

### During Development (Fast Feedback)

```bash
# Single file
uv run pytest -n auto tests/test_specific.py -v

# Single test
uv run pytest -n auto tests/test_specific.py::test_fn -v

# Match by name
uv run pytest -n auto -k "keyword" -v
```

### Before Committing (Full Validation)

```bash
# Full local Python suite (runs in parallel)
uv run pytest -n auto
```

### CI Runs (What GitHub Actions Does)

```bash
# With coverage, skip slow tests
uv run pytest --cov=shamir --cov-branch --cov-report=xml -n auto -m "not slow and not benchmark and not timing"
```

### Slow Tests

The `slow` marker identifies tests that take longer or exercise large inputs. It is separate from the `timing` marker; slow tests are not constant-time checks. CI excludes slow tests, benchmarks, and timing diagnostics. To run slow tests without timing diagnostics:

```bash
uv run pytest -m "slow and not timing" -v
```

## Test Markers

- `slow`: Tests that take longer than the regular unit suite or exercise large inputs. This marker is independent of timing diagnostics.
- `benchmark`: Performance benchmarks, primarily under `tests/benchmarks/`, using pytest-codspeed.
- `timing`: Opt-in statistical timing diagnostics. The default pytest configuration excludes this marker; timing diagnostics do not establish a constant-time guarantee. Enhanced statistical tests require SciPy and skip when it is unavailable.

CI excludes tests marked `slow`, `benchmark`, and `timing`. The default local pytest configuration excludes only `timing`.

## Test Files

- `tests/test_shamir.py`: Public API validation and split/combine behavior.
- `tests/test_rust_backend.py`: Required native backend dispatch and parity checks against `tests/python_reference.py`, a test-only Python oracle.
- `tests/math/` and `tests/utils/`: Tests for Python GF(256) and polynomial reference utilities; production split/combine operations use Rust.
- `tests/test_edge_cases.py`, `tests/test_dealer_honesty.py`, `tests/test_security_properties.py`, `tests/test_fuzz_comprehensive.py`, and `tests/test_stress.py`: API edge cases and generated-input scenarios. These tests do not provide a general share-authentication or integrity guarantee.
- `tests/test_constant_time_ops.py` and `tests/test_enhanced_timing.py`: Opt-in timing diagnostics; see “Timing Diagnostics” below. Enhanced statistical diagnostics require SciPy.
- `tests/test_timing_selection.py`: Verifies default collection and documented pytest selector behavior.
- `tests/benchmarks/`: CodSpeed benchmarks for split, combine, round trips, field math, and polynomial utilities.

## Property-Based Testing

Property-based tests exercise reconstruction for valid generated shares, parameter boundaries, share structure, and GF(256)/polynomial reference properties. A set of at least the threshold number of shares from the same split is expected to reconstruct the secret. Fewer than the original threshold are insufficient; `combine` does not know that threshold and may return an incorrect value without an error.

`combine` checks share count, minimum and equal lengths, and duplicate x-coordinates. It does not authenticate share values or detect arbitrary tampering, so do not treat corruption scenarios in tests as an integrity guarantee.

## Timing Diagnostics

Horcrux makes no constant-time guarantee. Tests marked `timing` are opt-in statistical diagnostics, not security proofs. Execution time varies with the Python/Rust runtime, compiler, processor, scheduler, and system load. Passing results do not prove the absence of side channels, and a failure does not by itself establish an exploitable leak.

Run the diagnostics explicitly with:

```bash
uv run pytest -m timing -v
```

The enhanced statistical diagnostics require SciPy and are skipped when it is unavailable. The default pytest configuration excludes `timing` tests; CI also excludes `slow` and `benchmark` tests.

## When Tests Fail

1. **Read the error**: Pytest output shows exact line and assertion
2. **Reproduce locally**: Run single test with `-v` flag
3. **Check assumptions**: Verify test data matches expected behavior
4. **Use debugger**: `pytest --pdb` drops into debugger on failure
5. **Check CI logs**: GitHub Actions shows full output

## Coverage

Coverage is measured with pytest-cov and uploaded by CI. The repository does not configure a minimum coverage percentage. Use branch coverage when measuring locally:

```bash
uv run pytest -n auto --cov=shamir --cov-branch --cov-report=term-missing
uv run pytest -n auto --cov=shamir --cov-branch --cov-report=xml
uv run pytest -n auto --cov=shamir --cov-branch --cov-report=html
```

## Test Organization Best Practices

### File Naming

- Test files should match source files: `test_<module>.py`
- Special test files use descriptive names: `test_fuzz_comprehensive.py`, `test_enhanced_timing.py`

### Test Function Naming

- Use descriptive names: `test_split_basic_functionality`
- Include edge case description: `test_split_with_zero_threshold_raises`
- Avoid generic names: `test_1`, `test_basic`

### Test Structure

Follow the Arrange-Act-Assert pattern:

```python
def test_split_basic_functionality():
    # Arrange
    secret = b"test secret"
    parts_count = 5
    threshold = 3

    # Act
    parts = split(secret, parts_count, threshold)

    # Assert
    assert len(parts) == parts_count
    assert all(len(part) == len(secret) + 1 for part in parts)
```

### Fixtures

- Use fixtures for common test data
- Keep fixtures in `conftest.py`
- Use parametrized fixtures for variations

### Parameterization

Use `@pytest.mark.parametrize` for testing multiple inputs:

```python
@pytest.mark.parametrize(
    "parts,threshold",
    [
        (3, 2),
        (5, 3),
        (7, 4),
    ],
)
def test_split_various_thresholds(parts, threshold):
    secret = b"test"
    result = split(secret, parts, threshold)
    assert len(result) == parts
```
