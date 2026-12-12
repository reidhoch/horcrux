# Horcrux Development Guidelines

> **Audience**: LLM-driven engineering agents and human developers

Horcrux is a Python package for Shamir's Secret Sharing. The Python API validates
inputs and dispatches production `split` and `combine` operations to the required
Rust/PyO3 extension, `shamir._native`. The implementation uses GF(256).

## Required Development Workflow

Before committing a code change, run these commands in sequence:

```bash
uv sync                              # Install the package and development tools
# Run configured hooks, including ty, Ruff, and Gitleaks
uv run prek run --all-files
uv run pytest -n auto                # Run the local Python test suite
```

All three should pass before the change is considered ready. CI additionally runs
separate Rust checks and a Python version matrix with its own test-marker filter.

## Repository Structure

| Path                 | Purpose                                                  |
| -------------------- | -------------------------------------------------------- |
| `shamir/__init__.py` | Public Python facade for `split` and `combine`           |
| `shamir/_native.*`   | Required compiled Rust/PyO3 extension                    |
| `shamir/math/`       | Python GF(256) reference helpers for tests and benchmarks |
| `shamir/utils/`      | Python polynomial reference helper for tests/benchmarks  |
| `shamir/errors.py`   | Error enum used by some Python-side validation           |
| `rust/`              | Rust implementation of the production native backend    |
| `tests/`             | Pytest suite with markers (see `TESTING.md`)              |
| `examples/`          | Demonstration projects                                   |

## Core API

**Public Exports** (from `shamir/__init__.py`):

- `split(secret, parts, threshold, rng=None) -> Shares` - Split a non-empty secret
  up to 100 MiB; `2 <= threshold <= parts <= 255`
- `combine(parts: Shares) -> bytearray` - Reconstruct secret
- `__version__` - Package version string

**Type Aliases**: `Share: TypeAlias = bytearray`, `Shares: TypeAlias = list[Share]`

**Design Principles**:

- Minimal surface area - only essential functions exported
- Simple signatures - standard Python types only
- Explicit over implicit - all parameters required (except optional `rng`)
- Fail fast - reject invalid input; the `Error` enum covers some Python-side
  validation messages, while the native backend also has its own error paths

## Mathematical Foundation

- **Field**: GF(256); production field operations are in `rust/src/field.rs`. The
  Python helpers in `shamir/math/` are for reference, tests, and benchmarks. Do not
  implement field arithmetic with ordinary Python `+`, `*`, or `/`.
- **Polynomial construction**: Each secret byte gets its own random polynomial
  with degree `threshold - 1`.
- **Interpolation**: The Rust backend uses Lagrange interpolation over GF(256)
  to reconstruct secrets.
- **Threshold privacy**: Shamir's threshold property assumes uniformly random
  non-constant polynomial coefficients. Use the default cryptographic RNG in
  production.

## Share Format

`[y_values..., x_coordinate]` (secret_length + 1 bytes)

- Generated x-coordinates are in the range 1–255 and stored as the last byte
- Y-values occupy indices `0 .. secret_length - 1`
- Share length is `secret_length + 1`; shares do not store the original threshold
- See `shamir/__init__.py` for usage examples

`combine` checks share count, lengths, and duplicate x-coordinates. It does not
know the original threshold or authenticate shares; insufficient or altered shares
can produce an incorrect result without an error.

## Code Conventions

### Type Annotations

- Use complete type hints for public Python interfaces; use `bytearray` for mutable
  bytes and `bytes` for immutable data.
- Prefer `object` or specific unions over `Any`; use literal types for constrained
  values where they improve clarity.
- `ty` is configured for type checking. `mypy` is a development dependency, but it
  is not a configured hook or CI check.

### Error Handling

- Reuse `Error` enum messages for Python facade validations where applicable.
- Do not assume every validation message is defined in `shamir/errors.py`; inspect
  the Python and Rust paths when changing error behavior.

### Ruff Configuration

- **All rules enabled**: `select = ["ALL"]` with minimal ignores
- **Line length**: 88 characters (Black-compatible)
- **Docstring style**: Google format for all public functions

### Implementation Practices

- The Python `Polynomial` helper uses `__slots__`; production polynomial work is
  implemented in Rust.
- Profile before optimizing, and avoid unnecessary allocations in hot loops.
- Type hints document interfaces and enable static checking; they do not make
  Python code run faster.

## Security Guidelines

This is a **security-focused library**. Keep these limits and practices clear:

1. **Timing and zeroization**: The project makes no constant-time or zeroization
   guarantee. Timing tests are diagnostics, not evidence of a constant-time
   implementation; Python and Rust may retain secret copies in memory.
2. **No secret leakage**: Do not log secrets or include them in error messages.
3. **Cryptographic RNG**: `split` defaults to `SystemRandom`. Use a custom RNG only
   for tests, reproducibility, or a carefully designed RNG integration.
4. **Input validation and share integrity**: Validate inputs, but do not describe
   `combine` as authenticating shares. Altered shares can corrupt reconstruction.
5. **Resource limits**: `MAX_SECRET_SIZE` is 100 MiB. Parts and thresholds are
   limited to 255.

**See SECURITY.md for detailed cryptographic standards and threat model considerations**

## Common Pitfalls

### Galois Field Gotchas

1. **No standard operators**: Cannot use `+`, `*`, `/` on GF(256) elements
   - In Python reference utilities, use `shamir.math.add()`,
     `shamir.math.mul()`, and `shamir.math.div()`; production operations run in
     Rust.
   - Standard Python operators give wrong results (modulo 256 ≠ GF(256))

2. **Zero handling**: Division by zero is undefined in GF(256)
   - Check for zero denominators before calling `div()`

3. **Field size limitation**: GF(256) only represents 0-255
   - Each byte needs separate polynomial

### Threshold vs Degree Confusion

- **Threshold**: Minimum parts needed to reconstruct
- **Polynomial degree**: `threshold - 1`
- Example: 3-of-5 sharing uses degree-2 polynomial

### Off-by-One Errors

- **X-coordinates**: Stored as 1-255 (not 0-254), generated via `x_coords[i] + 1`
- **Array indexing**:
  - Part length: `secret_length + 1` (y-values + x-coordinate)
  - X-coordinate is always last byte: `part[-1]`

## Writing Style

Be brief and to the point. Do not regurgitate information easily gleaned from code, except to guide the reader to where the code is located.

**NEVER** use "This isn't..." or "not just..." constructions. State what something IS directly:

- ❌ "This isn't X, it's Y" or "Not just X, but Y"
- ✅ "This is Y"

## Testing

**Quick Commands:**

- Single test: `uv run pytest -n auto tests/test_specific.py::test_fn -v`
- Full suite: `uv run pytest -n auto`
- With coverage: `uv run pytest -n auto --cov=shamir --cov-branch`

**Standards:**

- Every test: atomic, self-contained, single functionality
- Use parameterization for multiple examples
- Imports at top of file (never in test body)
- Explicit byte literals: `b"Hello"` not string encodings

The default pytest configuration excludes timing tests. CI also excludes slow and
benchmark tests; see `TESTING.md` for the exact selectors and timing diagnostics.

## Key Commands

### Validation

- **Linting**: `uv run ruff check shamir scripts`
- **Formatting**: `uv run ruff format --check shamir scripts`
- **Type checking**: `uv run ty check`
- **All Checks**: `uv run prek run --all-files`
- **Rust formatting**: `cargo fmt --manifest-path rust/Cargo.toml -- --check`
- **Rust linting**:
  `cargo clippy --manifest-path rust/Cargo.toml --locked --all-targets -- -D warnings`
- **Rust tests**: `cargo test --manifest-path rust/Cargo.toml --locked`

### Security Scans

- **Configured local checks**: `uv run prek run --all-files` includes Gitleaks.
- **CI security checks**: Separate workflows include CodeQL, Semgrep, Bandit,
  pip-audit, Scorecards, and dependency review.

### Development

- **Sync dependencies**: `uv sync` (CI uses `uv sync --locked --group dev`)
- **Update lock**: `uv lock --upgrade`
- **Run example**: `uv run python examples/hello.py`

## Critical Patterns

### Build Issues

1. **Dependencies/native extension**: Run `uv sync` first. The public API requires
   the compiled `shamir._native` extension. If an existing editable install is
   missing it, run `uv sync --reinstall-package horcrux` to rebuild the package.
2. **Hook failures**: Run `uv run prek run --all-files` to see failures.
3. **Type errors**: Run `uv run ty check` and review the `ty` settings in
   `pyproject.toml`.
4. **Coverage failures**: Add tests for uncovered branches. CI uploads coverage but
   no 100% coverage threshold is configured.

### When Tests Fail

1. Read pytest output - shows exact line and assertion
2. Reproduce locally with `-v` flag
3. Use `pytest --pdb` to drop into debugger on failure

### When Pre-commit Fails

1. **Ruff formatting**: `uv run ruff format shamir scripts` then review the diff.
2. **Ruff linting**: `uv run ruff check shamir scripts` and fix reported issues.
3. **`ty` errors**: Add or correct type annotations and check `pyproject.toml`.
4. **Gitleaks**: Remove secrets; never commit credentials.

## Dependency Management

- **Python dependencies**: No Python runtime dependencies are declared; the
  package still requires its compiled Rust extension.
- **Justify additions**: Strong rationale required, evaluate 2-3 alternatives
- **Security first**: All dependencies reviewed for CVEs, Scorecard rating
- **See CONTRIBUTING.md for detailed dependency and versioning guidelines**

## CI/CD

- Python jobs run on Python 3.11–3.15, install with
  `uv sync --locked --group dev`,
  run Ruff, and test with `-m "not slow and not benchmark and not timing"`.
- A separate Rust job runs formatting, Clippy, and `cargo test` with stable Rust;
  `rust/Cargo.toml` declares Rust 1.85 as the minimum version.
- A separate Prek job runs configured hooks on all files. Coverage is uploaded;
  no 100% coverage threshold is configured.
- The package uses Maturin to build the PyO3 extension.
- Security scanning runs in separate workflows; see the security workflow files.

## Code Review

**Focus on:**

- Does this advance the codebase in the intended direction?
- API design and naming clarity
- Security implications (timing limitations, share integrity, secret leakage)
- Specific, actionable feedback (not generic "add more tests")

**See CONTRIBUTING.md for detailed code review guidelines, examples, and checklist**
