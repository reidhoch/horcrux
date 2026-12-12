# Security

## Implementation and guarantees

The Python API validates inputs and dispatches production `split` and `combine`
operations to the required Rust/PyO3 extension, `shamir._native`. Python helpers
under `shamir/math/` and `shamir/utils/` are reference, test, and benchmark code.

Shamir's threshold confidentiality depends on correctly generated shares and
independent, uniformly random non-constant polynomial coefficients. With those
conditions, fewer than the threshold number of shares reveal no information about
the secret values. This property does not provide share authentication or
integrity.

Horcrux makes no constant-time or zeroization guarantee. The native backend has not
been formally verified for constant-time behavior; execution time may vary with
inputs, compiler, processor, and runtime. Timing tests are diagnostic and do not
prove the absence of side channels. Python and Rust may retain secret copies in
memory after an operation.

## API limits and share format

`split` accepts a non-empty `bytes` secret up to 100 MiB and requires
`2 <= threshold <= parts <= 255`. It defaults to `SystemRandom`. A predictable or
otherwise non-cryptographic custom RNG can weaken secrecy.

Generated shares use the format `[y_values..., x_coordinate]`: the y-values are
followed by a final x-coordinate byte, and each share is one byte longer than the
secret. `split` generates distinct x-coordinates in the range 1–255. Shares do not
store the threshold or an authentication tag. Share length reveals the secret
length.

`combine` checks that it receives at least two shares, that each share has at least
two bytes, that all shares have the same length, and that their final-byte
x-coordinates are distinct. It does not verify that the supplied x-coordinates are
in the generated range, know the threshold used by `split`, or authenticate share
contents. Supply at least the original threshold number of shares. Too few or
altered shares can produce an incorrect result without an error.

Shares created by versions 1.1.0–1.3.0 may contain a legacy `0x01` prefix and are
not compatible with the current format. Re-split affected secrets from the
original secret before relying on the current implementation.

## Threat model

Horcrux provides threshold confidentiality for a correctly generated share set.
It does not protect against:

- Compromise of the threshold number of shares.
- Tampering, substitution, or corruption of shares. `combine` provides no
  authenticity or integrity check.
- Timing, cache, power, or other side-channel observation.
- Exposure of the secret or shares in process memory, logs, backups, or storage.
- Disclosure of metadata such as the secret length.
- Weak randomness supplied through a custom RNG.

## Handling secrets and shares

- Use the default `SystemRandom` source in production. Supply a custom RNG only for
  tests or when its cryptographic security has been independently established.
- Choose the threshold and number of shares for the required recovery and trust
  model; no single configuration fits every use case.
- Treat every share as sensitive. Protect shares in transit and at rest, including
  local storage, backups, and removable media. Use access controls and encryption
  appropriate to the data and environment.
- If tamper detection is required, use an application-level authenticated format;
  Horcrux does not authenticate shares.
- Protect the reconstructed secret and do not log secret or share contents.
- Do not rely on clearing a Python or Rust buffer to erase all copies from memory.

## Automated checks and review configuration

`.github/workflows/security.yaml` runs on pushes and pull requests to `develop` and
on Mondays at 00:30 UTC. It runs Semgrep CE with the `p/default`, `p/python`,
`p/security-audit`, `p/owasp-top-ten`, and `p/secrets` configurations, uploads SARIF,
and runs Bandit, `pip-audit`, and Gitleaks. These automated checks can find some
issues; they do not establish that the package is secure.

`.github/CODEOWNERS` lists `@reidhoch` as the owner for all paths. The checked-in
`.cm/gitstream.cm` configuration declares a `require-reviewers@v1` rule for its
security-sensitive Python path matcher when the pull request author is not
`reidhoch`. The matcher covers `shamir/math/`, `shamir/utils/`, `shamir/errors.py`,
and `shamir/__init__.py`; it does not cover `rust/`. This describes checked-in
configuration and does not assert GitHub branch-protection settings.
