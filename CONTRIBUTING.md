# Contributing to Horcrux

Thank you for your interest in contributing to Horcrux! This document provides guidelines for code review, dependency management, versioning, and other contribution practices.

## Code Review Guidelines

### Philosophy

Code review is about maintaining a healthy codebase while helping contributors succeed. The burden of proof is on the PR to demonstrate it adds value in the intended way. Your job is to help it get there through actionable feedback.

**Critical**: This is a security-focused library. A perfectly written PR that adds unwanted functionality must still be rejected. The code must advance the codebase in the intended direction, not just be well-written. When rejecting, provide clear guidance on how to align with project goals.

Be friendly and welcoming while maintaining high standards. Call out what works well - this reinforces good patterns. When code needs improvement, be specific about why and how to fix it. Remember that PRs serve as documentation for future developers.

### Focus On

- **Does this advance the codebase in the intended direction?** (Even perfect code for unwanted features should be rejected)
- **API design and naming clarity** - Identify confusing patterns (e.g., parameter values that contradict defaults) or non-idiomatic code (mutable defaults, etc.). Contributed code will need to be maintained indefinitely, and by someone other than the author (unless the author is a maintainer).
- **Security implications** - Does this expose secrets, assume shares are authentic, or imply constant-time or zeroization guarantees the package does not make?
- **Suggest specific improvements**, not generic "add more tests" comments
- **Think about API ergonomics and learning curve** from a user perspective

### For Agent Reviewers

- **Read the full context**: Always examine related files, tests, and documentation before reviewing
- **Check against established patterns**: Look for consistency with existing codebase conventions
- **Verify functionality claims**: Don't just read code - understand what it actually does
- **Consider edge cases**: Think through error conditions and boundary scenarios
- **Test the PR**: Check out the branch and run tests locally if possible

### Avoid

- Generic feedback without specifics
- Hypothetical problems unlikely to occur
- Nitpicking organizational choices without strong reason
- Summarizing what the PR already describes
- Star ratings or excessive emojis
- Bikeshedding style preferences when functionality is correct
- Requesting changes without suggesting solutions
- Focusing on personal coding style over project conventions

### Tone

- Acknowledge good decisions ("This API design is clean")
- Be direct but respectful
- Explain impact ("This will confuse users because...")
- Remember: Someone else maintains this code forever

### Decision Framework

Before approving, ask yourself:

1. Does this PR achieve its stated purpose?
2. Is that purpose aligned with where the codebase should go?
3. Would I be comfortable maintaining this code?
4. Have I actually understood what it does, not just what it claims?
5. Does this change introduce technical debt?
6. Are there security implications I need to consider?

If something needs work, your review should help it get there through specific, actionable feedback. If it's solving the wrong problem, say so clearly.

### Review Comment Examples

**Good Review Comments:**

❌ "Add more tests"
✅ "The `div` method needs tests for the edge case where a=0 (`shamir/math/__init__.py:42`)"

❌ "This API is confusing"
✅ "The parameter name `data` is ambiguous - consider `secret` to match the `split()` function signature (`shamir/__init__.py:77`)"

❌ "This could be better"
✅ "This approach works but creates a circular dependency. Consider moving the validation to `shamir/errors.py`"

❌ "Security concerns"
✅ "This error path includes secret material in its message. Keep secret bytes out of errors and logs."

### Review Checklist

Before approving, verify:

- [ ] Python workflow passes (`uv sync`, configured Prek hooks, and pytest); run Rust checks for Rust changes
- [ ] Changes align with repository patterns and conventions
- [ ] API changes are documented and backwards-compatible where possible
- [ ] Python facade validation reuses `Error` messages where applicable; native error paths are reviewed separately
- [ ] Tests cover new functionality and edge cases
- [ ] Security limitations are respected: no constant-time or zeroization guarantee, and shares are not authenticated
- [ ] Dependencies justified if any added
- [ ] Type checks pass through the configured `ty` hook

## Dependency Management

### Philosophy

- **Minimal dependencies**: No Python runtime dependencies are declared; the package requires its compiled Rust extension
- **Justify additions**: New dependencies must have strong rationale
- **Security first**: All dependencies reviewed for security advisories

### Adding Dependencies

Before adding a dependency:

1. **Question necessity**: Can we implement this ourselves?
2. **Evaluate alternatives**: Compare 2-3 options if available
3. **Check maintenance**: Is the package actively maintained?
4. **Review security**: Check for known CVEs, Scorecard rating
5. **Consider size**: Keep installation footprint minimal

### Dependency Updates

- **Security updates**: Apply immediately when CVEs are disclosed
- **Minor updates**: Update during normal maintenance
- **Major updates**: Evaluate breaking changes, update when stable
- **Lock file**: Commit `uv.lock` changes with dependency updates

## API Stability & Versioning

### Semantic Versioning

- Stable release tags use the `vMAJOR.MINOR.PATCH` format.
- `scripts/set_release_version.py` validates the release tag and updates the Rust package version in `rust/Cargo.toml` and `rust/Cargo.lock`.
- **MAJOR**: Breaking changes to public API
- **MINOR**: New features, backward-compatible
- **PATCH**: Bug fixes, no API changes

### Backward Compatibility

- **Public API is sacred**: Breaking changes require major version bump
- **Internal APIs can change**: Anything not in `__all__` is internal

### What Constitutes Breaking Changes

- Removing or renaming public functions
- Changing function signatures (parameters, return types)
- Changing error types or messages users may depend on
- Modifying behavior of existing functionality (even bug fixes sometimes)

## Examples Directory

### Purpose

Examples demonstrate real-world usage patterns for users. They should be:

- **Simple**: Focus on one use case
- **Complete**: Runnable without modification
- **Practical**: Solve actual problems users might have

### Current Examples

- `hello.py` - Basic string splitting/combining
- `password.py` - Secure password sharing
- `image.py` - Binary data handling

### Adding New Examples

Consider adding examples for:

1. **Common use cases**: If users frequently ask about it
2. **Non-obvious patterns**: Integration with specific frameworks
3. **Best practices**: Demonstrate secure usage patterns

Each example should:

- Have descriptive filename (verb_noun.py pattern)
- Include docstring explaining purpose
- Show imports explicitly
- Use realistic data/scenarios
- Add to examples group in pyproject.toml if new deps needed

## Performance

When optimizing:

- Profile first and focus on measured hot paths.
- Use the benchmark tests under `tests/benchmarks/` for representative measurements; the project includes `pytest-codspeed` as a development dependency.
- Timing tests and benchmarks are diagnostics, not evidence of constant-time behavior.

## CI/CD

### Continuous Integration

- **Python versions**: CI runs Python tests on 3.11–3.15 after `uv sync --locked --group dev`.
- **Python checks**: Ruff format and lint checks run in the Python jobs; pytest runs with coverage and excludes slow, benchmark, and timing tests.
- **Configured hooks**: A separate Prek job runs the hooks from `.pre-commit-config.yaml`, including `ty`.
- **Rust checks**: A separate job runs formatting, Clippy, and Rust tests with stable Rust; `rust/Cargo.toml` declares Rust 1.85 as the minimum.
- **Coverage**: Coverage is uploaded to Codecov; no 100% coverage threshold is configured.
- `mypy` is a development dependency but is not a configured hook or CI check.

### Build System

- **Build backend**: Maturin builds the required Rust/PyO3 extension.
- **Dependency management**: `uv` installs and manages project and development dependencies.
- **Publishing**: The GitHub release workflow builds distributions with Maturin and publishes them to PyPI using OIDC trusted publishing; see [Release Process](#release-process).

### Security Workflows

The dedicated `.github/workflows/security.yaml` runs on pushes and pull requests to `develop`, and weekly on Monday at 00:30 UTC:

- **Semgrep**: Static analysis; its SARIF report is uploaded to GitHub Security.
- **Bandit**: Python security linting.
- **pip-audit**: Dependency vulnerability scanning.
- **Gitleaks**: Secret scanning.

Separate workflows also run CodeQL, Scorecards, and dependency review.

### Prek Hooks

The project uses [Prek](https://github.com/j178/prek) with the hooks configured in `.pre-commit-config.yaml`:

```bash
# Install the Git hooks
uv run prek install

# Run all hooks
uv run prek run --all-files
```

**Configured hooks:**

- General pre-commit checks
- `ty` (type checking)
- Ruff check and format
- Gitleaks (secret detection)

Run type and Ruff checks directly when troubleshooting:

```bash
uv run ty check
uv run ruff check shamir scripts
uv run ruff format --check shamir scripts
```

## Development Workflow

### Setting Up

```bash
# Clone repository
git clone https://github.com/rhochstedler/horcrux.git
cd horcrux

# Install the package and development dependencies; this builds the native extension
uv sync

# Install Git hooks
uv run prek install
```

The package requires a Rust toolchain; `rust/Cargo.toml` declares Rust 1.85 as the minimum version.

### Making Changes

1. **Create branch**: `git checkout -b feature/your-feature`
2. **Make changes**: Edit code, add tests, update docs
3. **Run tests**: `uv run pytest -n auto`
4. **Run checks**: `uv run prek run --all-files`
5. **Commit**: `git commit -m "Description of changes"`
6. **Push**: `git push origin feature/your-feature`
7. **Open PR**: Create pull request on GitHub

### Before Committing

Run the local Python checks in sequence:

```bash
uv sync                              # Install dependencies
uv run prek run --all-files          # Configured hooks, including ty, Ruff, and Gitleaks
uv run pytest -n auto                # Run the local Python test suite
```

For Rust changes, also run the Rust CI checks:

```bash
cargo fmt --manifest-path rust/Cargo.toml -- --check
cargo clippy --manifest-path rust/Cargo.toml --locked --all-targets -- -D warnings
cargo test --manifest-path rust/Cargo.toml --locked
```

## Adding to Public API

Before adding new public functions:

1. **Question necessity**: Can this be achieved with existing API?
2. **Consider ergonomics**: Will this be intuitive to users?
3. **Check consistency**: Does it match existing naming/signature patterns?
4. **Document thoroughly**: Google-style docstrings with examples
5. **Add to `__all__`**: Explicitly export in `shamir/__init__.py`

The public API (defined in `__all__`) is sacred - any changes require careful consideration:

- Adding functions: Ensure they solve real user problems
- Changing signatures: Requires major version bump
- Removing functions: Coordinate public API removals and migration guidance with maintainers.

## Pull Request Guidelines

### PR Title

Use conventional commit format:

- `feat: Add new feature`
- `fix: Fix bug in combine()`
- `docs: Update README`
- `test: Add tests for edge case`
- `refactor: Simplify polynomial evaluation`
- `perf: Optimize GF(256) operations`
- `chore: Update dependencies`

### PR Description

Include:

1. **What**: What does this PR do?
2. **Why**: Why is this change needed?
3. **How**: How does it work (if non-obvious)?
4. **Testing**: How was this tested?
5. **Breaking changes**: List any breaking changes (if MAJOR version bump)

### PR Checklist

- [ ] Tests pass locally (`uv run pytest -n auto`)
- [ ] Pre-commit checks pass (`uv run prek run --all-files`)
- [ ] New functionality has tests
- [ ] Documentation updated (if needed)
- [ ] Follows coding conventions (see AGENTS.md)
- [ ] No security implications (see SECURITY.md)

## Release Process

Releases use stable `vMAJOR.MINOR.PATCH` tags. Publish a GitHub Release for the tag to trigger `.github/workflows/publish.yaml`:

1. The workflow runs `uv run --no-sync python scripts/set_release_version.py "$RELEASE_TAG"` to update the Rust package version in `rust/Cargo.toml` and `rust/Cargo.lock` from the release tag.
2. Maturin builds platform wheels and a source distribution.
3. The workflow publishes the distributions to PyPI using OIDC trusted publishing.

## Getting Help

- **Questions**: Open a discussion on GitHub
- **Bugs**: Open an issue with reproduction steps
- **Security**: See SECURITY.md for security properties, limitations, and handling guidance
- **Feature requests**: Open an issue describing use case

## License

By contributing, you agree that your contributions will be licensed under the project's license.
