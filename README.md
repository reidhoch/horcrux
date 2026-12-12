[![codecov](https://codecov.io/gh/reidhoch/horcrux/branch/develop/graph/badge.svg?token=7DYAQIUMS2)](https://codecov.io/gh/reidhoch/horcrux)
[![PyPI version](https://badge.fury.io/py/horcrux.svg)](https://badge.fury.io/py/horcrux)
[![License](https://img.shields.io/badge/License-MPL--2.0-yellowgreen)](https://github.com/reidhoch/horcrux/blob/develop/LICENSE)
[![Sanity tests](https://github.com/reidhoch/horcrux/workflows/Sanity%20tests/badge.svg?branch=develop)](https://github.com/reidhoch/horcrux/actions/workflows/ci.yaml)

# Horcrux

> A Python package with a Rust core for Shamir's Secret Sharing, based on HashiCorp Vault's approach.

Horcrux splits a secret into shares. Any threshold number of correctly generated shares reconstructs the original secret. Fewer than the threshold reveal no information about secret values. This holds when the library samples the non-constant polynomial coefficients independently and uniformly at random. Horcrux does not authenticate shares, so protect shares from tampering.

## Why use secret sharing?

Storing a password, an encryption key, or a wallet seed in one place puts everything at risk. If you lose that one copy, you lose the secret. If an attacker finds it, they get everything.

Secret sharing solves both problems. Split your secret into N shares, and any K shares can reconstruct it. This gives you:

- Lose up to (N-K) shares and still recover the secret
- Force an attacker to compromise K locations instead of one
- Distribute trust across multiple parties, with no single party holding enough shares to reconstruct the secret

## Features

- No third-party Python runtime dependencies: the package uses a compiled Rust extension.
- Information-theoretic threshold confidentiality: correctly generated below-threshold shares reveal no secret-value information when the library samples non-constant coefficients independently and uniformly at random.
- Rust-backed operations: the split and combine hot loops run in native code.
- Input size bound: MAX_SECRET_SIZE limits secrets to 100MiB.
- Parity-tested: the test suite checks native results against the Python reference.
- Type annotations: the package ships PEP 561 type information, and `ty` is the configured checker.
- CPython 3.11+: the project publishes stable-ABI wheels for supported platforms.
- Based on HashiCorp Vault's implementation of Shamir's Secret Sharing.
- Security monitoring: CI runs automated SAST, dependency scanning, and secrets detection.

## Installation

```bash
pip install horcrux
```

The project publishes prebuilt wheels for CPython 3.11+ on Linux x86_64/aarch64,
macOS x86_64/arm64, and Windows x64. Source installs require Rust 1.85 or
newer. The package requires its native extension and has no pure-Python runtime
fallback.

Or with [uv](https://docs.astral.sh/uv/):

```bash
uv add horcrux
```

## Quick start

```python
from shamir import Shares, split, combine

# Your secret (password, key, seed phrase, etc.)
secret = b"correct-horse-battery-staple"

# Split into 5 shares, any 3 can reconstruct
shares: Shares = split(secret, parts=5, threshold=3)

# Distribute shares to different locations:
# - Share 1: Home safe
# - Share 2: Bank deposit box
# - Share 3: Trusted family member
# - Share 4: Cloud storage (encrypted)
# - Share 5: Office safe

# Later, recover from any 3 shares
recovered = combine([shares[0], shares[2], shares[4]])
assert recovered == secret
```

## Real-world examples

### Cryptocurrency wallet backup

Store your crypto wallet seed phrase across multiple locations. If you lose your house in a fire, backup shares in other cities can still recover your wallet. See [`examples/crypto_wallet.py`](examples/crypto_wallet.py) for the full example with multiple backup strategies.

```python
from examples.crypto_wallet import WalletBackup, BackupStrategy

# Your BIP39 seed phrase
seed = "witch collapse practice feed shame open despair creek road again ice least"

# Create backup with balanced strategy (5 shares, need 3)
backup = WalletBackup(seed, strategy=BackupStrategy.BALANCED)
shares = backup.create_shares()

# Store shares in geographically distributed locations
# Later, recover from any 3 shares
recovered_seed = WalletBackup.recover_seed([shares[0], shares[2], shares[4]])
```

Example configurations:

- 3 shares, threshold 2
- 5 shares, threshold 3
- 7 shares, threshold 4
- 9 shares, threshold 5

These values are examples, not security rankings. Choose a configuration based on recovery needs and compromise risks.

### Digital inheritance

Your family can access your digital assets after you pass away, but not before. Split passwords and account recovery information across family members and your estate lawyer. See [`examples/digital_inheritance.py`](examples/digital_inheritance.py) for the full example.

```python
from examples.digital_inheritance import setup_inheritance_package

# Package your digital assets
assets = {
    "password_manager_master": "your-master-password",
    "bitcoin_wallet_seed": "24 word seed phrase...",
    "recovery_email": "backup@example.com",
    "bank_account_info": "Account details...",
}

# Create 5 shares distributed to: Spouse, Children, Executor, Lawyer
shares = setup_inheritance_package(assets, num_shares=5, threshold=3)

# After legal declaration of death, any 3 beneficiaries can reconstruct
```

### More examples

- [`examples/hello.py`](examples/hello.py) - Basic usage demonstration
- [`examples/password.py`](examples/password.py) - Password generation and sharing
- [`examples/image.py`](examples/image.py) - Binary file splitting with CLI

## API reference

### Type aliases

For better documentation and type safety, the library provides these type aliases:

- `Share: TypeAlias = bytearray` - Individual secret share
- `Shares: TypeAlias = list[Share]` - Collection of shares

These aliases make function signatures more self-documenting and improve IDE support.

---

### `split(secret, parts, threshold, rng=None)`

Split a secret into cryptographic shares.

Parameters:

- `secret` (`bytes`): The secret data to split (max 100MiB)
- `parts` (`int`): Total number of shares to create (2-255)
- `threshold` (`int`): Minimum shares needed to reconstruct (`2 <= threshold <= parts <= 255`)
- `rng` (`Random`, optional): Random number generator. Defaults to `SystemRandom()` (cryptographically secure)

Returns: `Shares` (alias for `list[bytearray]`) - The generated shares

Raises: `ValueError` - If parameters are invalid (empty secret, secret > 100MiB, parts < threshold, values > 255, etc.)

Example:

```python
from shamir import Shares, split

secret = b"my-secret-key"
shares: Shares = split(secret, parts=5, threshold=3)
# Returns 5 shares, any 3 can reconstruct the secret
```

---

### `combine(parts)`

Reconstruct a secret from shares.

Parameters:

- `parts` (`Shares`): List of shares to combine. Provide at least two, and at least
  the threshold number created by the corresponding `split()` call.

Returns: `bytearray` - The reconstructed secret

Raises:

- `ValueError` - If you supply fewer than 2 parts, a part is too short, lengths
  differ, or the final-byte x-coordinates are not unique

Important: Shares do not store the threshold, so `combine()` cannot tell whether
you supplied enough shares. It checks the share count, minimum/equal lengths, and
duplicate final-byte x-coordinates, but it does not authenticate share values or
detect tampering. Too few or altered shares may produce an incorrect result
without an error. Provide at least the threshold used by the corresponding
`split()` call.

Example:

```python
from shamir import Shares, combine

selected_shares: Shares = [shares[0], shares[2], shares[4]]
recovered = combine(selected_shares)

print(recovered.decode("utf-8"))
```

## How it works

Horcrux implements Shamir's Secret Sharing over the Galois Field GF(256):

1. Polynomial construction: for each byte of the secret, create a random polynomial of degree (threshold-1) with the secret byte as the constant term.
2. Share generation: evaluate the polynomial at N different x-coordinates to produce N shares.
3. Secret recovery: use Lagrange interpolation to reconstruct the polynomial from any K shares, then evaluate at x=0 to recover the secret.
4. Security: for correctly generated shares, fewer than the threshold reveal no information about secret values. This holds when the library samples the non-constant coefficients independently and uniformly at random.

Each share consists of `[y_values..., x_coordinate]` and has `secret_length + 1`
bytes. `split()` stores the x-coordinate as the last byte, and it generates
coordinates in the range 1–255. The share does not store the original threshold.

Shares created by versions 1.1.0–1.3.0 may contain a legacy `0x01` prefix. They are
incompatible with the current format and may reconstruct incorrectly without an
error. Re-split affected secrets from the original.

## Security properties

### Information-theoretic security

Below-threshold confidentiality: for correctly generated shares, any collection below
the threshold reveals no secret-value information. This holds when the library
samples the non-constant polynomial coefficients independently and uniformly at
random. This is a confidentiality property. It does not provide share integrity or
authenticity.

### Security guarantees

- Information-theoretic threshold confidentiality: correctly generated below-threshold shares reveal no secret-value information. This holds when the library samples non-constant coefficients independently and uniformly at random.
- No share authenticity or integrity: `combine()` checks the structure of a share, not its contents or provenance. Altered or insufficient shares may produce an incorrect result without an error.
- Cryptographic RNG by default: `split()` defaults to `SystemRandom()`, which uses operating-system randomness.
- Input size bound: `MAX_SECRET_SIZE` limits secrets to 100MiB. Memory use also scales with the number of shares and the threshold, so callers must budget for the selected parameters.
- No local `unsafe` blocks: the Rust source in this repository uses safe Rust APIs. This does not cover unsafe code in dependencies, and it does not protect Python-managed buffers.

Timing and memory limitations:

Horcrux makes no constant-time guarantee. The project has not formally verified the
Rust implementation, and it has not audited the generated machine code across
compilers and processors. Execution time can depend on the compiler, the
processor, the runtime, and the system load. The marked statistical timing tests
are opt-in diagnostics. Passing results do not prove constant-time behavior.

Horcrux also makes no zeroization guarantee. Python and Rust may retain copies of
secret material after an operation. Clear returned bytearrays after use where
practical, but do not assume that clearing erases every copy.

### Threat model

Protected against:

- Confidentiality for fewer than the threshold number of correctly generated shares,
  provided the library samples the non-constant polynomial coefficients
  independently and uniformly at random.
- Loss of up to (parts-threshold) shares
- Requests to split secrets larger than the 100MiB input limit

Not protected against:

- Share-length metadata is visible, and each share reveals the original secret
  length.
- Compromise of threshold or more shares
- Tampering with, replacing, or mixing shares. `combine()` does not authenticate
  or integrity-check the contents of a share, so altered shares may produce
  incorrect output without an error.
- Timing and other side-channel attacks on the system running the code
- Disclosure of secret material from process memory or retained copies
- Social engineering to gather shares
- Compromised random number generator

### Best practices

1. Choose a threshold for your threat model: balance the shares needed for
   recovery against the risks of compromise and loss. There is no universal safe
   configuration.
2. Geographic distribution: store shares in different physical locations.
3. Multiple custodians: do not give one person multiple shares.
4. Secure storage and transit: protect each share at rest and in transit,
   including local backups. Use appropriate encryption and access controls.
5. Regular audits: periodically check that shares are still accessible.
6. Rotation after recovery: generate new shares after reconstruction (old shares may be compromised).

## Performance

- Native core: polynomial evaluation and reconstruction run in Rust. Validation and Python RNG calls remain in Python.
- Timing: performance depends on secret size, number of shares, threshold, and hardware. The benchmark suite covers split/combine operations.
- Scalability: the library supports up to 255 shares with any threshold, max 100MiB secret size.
- Time complexity: split is O(n×m×k), and combine is O(n×p + p²). Here, n is the secret length and m is the number of shares created. k is the threshold, and p is the number of shares passed to `combine()`.
- Split memory: O(n×m) output shares plus O(n×k) random coefficients.
- Combine memory: input shares remain caller-owned. The operation uses O(p) coordinate/basis storage, O(n) output, and a temporary copy of one input share.

Optimizations applied:

- Rust handles the per-byte polynomial evaluation and interpolation loops.
- The Python wrapper generates random coefficients once to preserve the existing RNG call contract.

Tested with:

- Secrets up to 100MiB (MAX_SECRET_SIZE limit)
- Up to 255 shares (maximum possible)
- Various threshold configurations (2-of-3 through 128-of-255)

## FAQ

Q: How many shares should I create?
A: Choose the total and threshold according to your availability and compromise
risks. There is no universal safe default. Use independent custodians or locations
when practical, and test recovery.

Q: What happens if I lose some shares?
A: You can lose up to (parts - threshold) shares and still recover. With 5 shares and threshold of 3, you can lose 2 shares.

Q: Can an attacker learn anything from one share?
A: A correctly generated share below the threshold reveals no information about secret
bytes. This property holds when the library samples the non-constant coefficients
independently and uniformly at random. Shares still reveal the secret length and
are not authenticated, so treat every share as sensitive.

Q: Should I encrypt shares before storing?
A: Yes. Treat every share as sensitive and protect it in local and remote storage
and during transfer. Horcrux does not encrypt or authenticate shares.

Q: Can I split already-encrypted data?
A: Yes. Secret sharing works on any binary data, including encrypted data, password hashes, or random keys.

Q: Is this the same as multi-sig cryptocurrency wallets?
A: The concept is similar, but the implementation differs. Multi-sig requires blockchain support. Secret sharing works for any secret (keys, passwords, files) and does not require blockchain.

Q: Can I use this for commercial projects?
A: Yes. The project is licensed under the MPL-2.0, which permits commercial use. See [LICENSE](LICENSE) for details.

Q: What is the maximum secret size?
A: 100MiB (`MAX_SECRET_SIZE`). Total memory use also depends on the number of shares and the threshold. For most use cases (passwords, keys, seed phrases), this is more than enough.

## Development

### Setup

```bash
# Clone repository
git clone https://github.com/reidhoch/horcrux.git
cd horcrux

# Install dependencies
rustup toolchain install stable
uv sync

# Install Git hooks
uv run prek install
```

The Python API requires the compiled Rust/PyO3 extension `shamir._native`.
`uv sync` builds it with Maturin. If an existing editable install is missing
the extension, run `uv sync --reinstall-package horcrux` to rebuild it.

### Running tests

```bash
# Run full test suite
uv run pytest -n auto

# Run Rust unit tests
cargo test --manifest-path rust/Cargo.toml --locked

# With coverage report
uv run pytest --cov=shamir --cov-branch --cov-report=html

# Run specific test file
uv run pytest tests/test_shamir.py -v

# Run with parallelization (skip slow tests)
uv run pytest -n auto -m "not slow and not timing"

# Run slow tests without statistical timing diagnostics
uv run pytest -m "slow and not timing" -v

# Run statistical timing diagnostics explicitly
uv run pytest -m timing -v

# Run property-based fuzz tests
uv run pytest tests/test_fuzz_comprehensive.py -v
```

### Running benchmarks

```bash
# Run benchmarks with pytest-codspeed
uv run pytest tests/benchmarks --codspeed

# Run benchmarks only (skip regular tests)
uv run pytest -m benchmark --codspeed

# Run regular tests without benchmarks
uv run pytest -m "not benchmark and not timing"
```

Benchmarks track performance of core operations across different configurations:

- Split/combine operations: 16 B, 256 B, 16 KB
- Share configurations: standard (5 parts/3 threshold)
- Roundtrip operations: complete split+combine cycles
- GF(256) math primitives: addition, multiplication, division, and inverse operations
- Polynomial operations: polynomial evaluation and Lagrange interpolation

### Code quality

```bash
# Run configured hooks
uv run prek run --all-files

# Individual checks
uv run ruff check shamir scripts          # Linting
uv run ruff format --check shamir scripts # Formatting
uv run ty check                            # Type checking
cargo fmt --manifest-path rust/Cargo.toml -- --check
cargo clippy --manifest-path rust/Cargo.toml --locked --all-targets -- -D warnings

# Security scanning
uv run bandit -r shamir/ -s B105  # Python security linting
uv run pip-audit --desc           # Dependency vulnerability scanning
```

### Contributing

See [`AGENTS.md`](AGENTS.md) for development guidelines, including:

- Code conventions and style requirements
- Testing best practices
- Security considerations
- API design principles
- Code review guidelines

All contributions must:

- Pass the configured checks and the relevant test suite. CI uploads coverage, but it does not enforce a percentage threshold.
- Pass ruff linting with all rules enabled
- Pass configured type checking with `ty`
- Include tests for new functionality
- Follow existing code patterns

## Comparison

| Feature | Horcrux | secretsharing | pyshamir |
|---------|---------|--------------|----------|
| Python Runtime Dependencies | 0 | 6+ | 2+ |
| Type Hints | Full (PEP 561) | Partial | None |
| Test Suite | Python and Rust | Python | Python |
| Native Rust Core | ✅ | ❌ | ❌ |
| Property Tests | ✅ | ❌ | ❌ |
| DoS Protection | ✅ | ❌ | ❌ |
| Security Scanning | ✅ | ⚠️ | ❌ |
| Performance | Optimized | Standard | Standard |
| Python 3.11+ | ✅ | ✅ | ✅ |
| Active Maintenance | ✅ | ⚠️ | ⚠️ |

## Changelog

See [Releases](https://github.com/reidhoch/horcrux/releases) for detailed version history.

Recent changes:

- Unreleased: removed share format versioning (breaking change)
  - Shares use a single format: `[y_values..., x_coordinate]` (secret_length + 1 bytes)
  - Removed the `version` parameter from `split()` and `combine()`
  - Shares created by v1.1.0–v1.3.0 may contain the legacy `0x01` prefix. The current format does not support it, so `combine()` treats the prefix as a y-value and silently reconstructs an incorrect secret. Re-split affected secrets from the original.
- v1.3.0: security hardening with statistical validation
  - Added an explicit `version` parameter to `combine()` for 100% reliable version detection
  - Improved version detection with majority voting (false positive rate: 1/256 → 1/65536)
  - Documented the Python constant-time limitations in the security documentation
  - Added statistical timing tests using the Kruskal-Wallis H-test to evaluate timing variation
  - New property-based fuzz tests with Hypothesis
  - 142 tests (9 new fuzz tests, 6 new enhanced timing tests)
- v1.2.0: security hardening and performance optimizations
  - Added the MAX_SECRET_SIZE (100MB) limit to prevent memory exhaustion DoS
  - Documented RNG and memory security guidance in the security documentation
  - Performance improvement from an optimized combine() loop
  - Memory reduction from the `__slots__` optimization
  - Added type aliases (Share, Shares) and Literal types for better type safety
  - Added the py.typed marker for PEP 561 compliance
  - New security workflow with Semgrep, Bandit, pip-audit, GitLeaks
- v1.1.0: added share format versioning with backward compatibility
- v1.0.7: security and property-based testing
- v1.0.0: initial stable release

## License

This project is licensed under the Mozilla Public License 2.0 (MPL-2.0).

This means you can:

- Use commercially
- Modify and distribute
- Use privately
- Include in larger proprietary works

You must:

- Include the license and copyright notice
- Disclose the source for MPL-licensed files
- State changes made to MPL-licensed files

See [LICENSE](LICENSE) for full details.

## Acknowledgments

- Based on [HashiCorp Vault's implementation](https://github.com/hashicorp/vault/tree/main/shamir) of Shamir's Secret Sharing
- Implements the algorithm described in [Shamir's 1979 paper](https://doi.org/10.1145/359168.359176): "How to share a secret"
- GF(256) arithmetic inspired by various SSS implementations and academic papers
- Testing approach inspired by property-based testing methodology

## Citation

If you use Horcrux in academic work, please cite:

```bibtex
@software{horcrux,
  author = {Hochstedler, Reid},
  title = {Horcrux: A Python implementation of Shamir's Secret Sharing},
  year = {2025},
  url = {https://github.com/reidhoch/horcrux}
}
```

## Star history

<a href="https://www.star-history.com/#reidhoch/horcrux&type=date&legend=top-left">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=reidhoch/horcrux&type=date&theme=dark&legend=top-left" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/svg?repos=reidhoch/horcrux&type=date&legend=top-left" />
   <img alt="Star History Chart" src="https://api.star-history.com/svg?repos=reidhoch/horcrux&type=date&legend=top-left" />
 </picture>
</a>

## Benchmarks

[![CodSpeed Badge](https://img.shields.io/endpoint?url=https://codspeed.io/badge.json)](https://codspeed.io/reidhoch/horcrux?utm_source=badge)

---

Questions? Open an [issue](https://github.com/reidhoch/horcrux/issues) or start a
discussion.

Security guidance: see [SECURITY.md](SECURITY.md) for the implementation's security
properties and limitations.
