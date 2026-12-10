# Copyright (c) 2022 Reid Hochstedler
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Python API for the Rust-backed Shamir's Secret Sharing implementation."""

from importlib.metadata import PackageNotFoundError, version
from random import Random, SystemRandom
from typing import Final, TypeAlias

from . import _native
from .errors import Error

__all__: list[str] = ["__version__", "combine", "split"]

try:
    __version__ = version("horcrux")
except PackageNotFoundError:  # pragma: no cover
    __version__ = "unknown"

MIN_PARTS: Final[int] = 2
MIN_THRESHOLD: Final[int] = 2
MIN_PART_LENGTH: Final[int] = 2
MAX_PARTS: Final[int] = 255
MAX_THRESHOLD: Final[int] = 255
MAX_SECRET_SIZE: Final[int] = (
    100 * 1024 * 1024
)  # 100MiB input cap; total memory also depends on parts and threshold.

# Type aliases for better documentation
# NOTE: `Share` is a mutable type (bytearray) for performance reasons.
#       Do not modify shares after creation, as this may lead to unexpected behavior.
Share: TypeAlias = bytearray
Shares: TypeAlias = list[Share]


def combine(parts: Shares) -> bytearray:
    r"""Combine is used to reconstruct a secret once a threshold is reached.

    Args:
        parts: List of secret parts to combine. Must all be the same length
            and include the x-coordinate in the last byte.

    Returns:
        The reconstructed secret as a bytearray.

    Raises:
        ValueError: If parts list has fewer than 2 elements, if parts have
                   mismatched lengths, if parts are too short, or if duplicate
                   parts are detected.

    Examples:
        >>> secret = combine(shares)

        Security Considerations:
            The Rust backend is not formally verified for constant-time behavior.
            Timing properties can depend on the compiler, processor, and runtime.
            Python and Rust may retain secret copies; this package does not guarantee
            zeroization. Clear the returned bytearray after use where practical.

    WARNING: This function does not validate the threshold. Ensure you
    provide at least the threshold number of parts used during split().
    Fewer parts will produce an incorrect result without error.

    WARNING: Shares created by versions 1.1.0-1.3.0 used a ``0x01`` version
    prefix. Those shares are no longer supported: feeding one here treats the
    prefix as a y-value and silently reconstructs an incorrect secret with no
    error. Re-split any secrets that were shared under those versions.
    """
    if len(parts) < MIN_PARTS:
        raise ValueError(Error.LESS_THAN_TWO_PARTS)
    first_part_len: int = len(parts[0])
    if first_part_len < MIN_PART_LENGTH:
        raise ValueError(Error.PARTS_MUST_BE_TWO_BYTES)
    if not all(len(part) == first_part_len for part in parts):
        raise ValueError(Error.ALL_PARTS_MUST_BE_SAME_LENGTH)

    num_parts: int = len(parts)
    x_samples: bytearray = bytearray(num_parts)
    # Bitset for O(1) duplicate detection (256 bytes vs set overhead)
    seen: bytearray = bytearray(256)

    for i in range(num_parts):
        sample: int = parts[i][first_part_len - 1]
        if seen[sample]:
            raise ValueError(Error.DUPLICATE_PART)
        seen[sample] = 1
        x_samples[i] = sample

    return _native.combine(parts, bytes(x_samples))


def _validate_split_params(
    secret: bytes,
    parts: int,
    threshold: int,
) -> None:
    """Validate parameters for split operation.

    Args:
        secret: The secret to validate.
        parts: Number of parts to create.
        threshold: Minimum parts needed to reconstruct.

    Raises:
        ValueError: If any parameter is invalid.
    """
    if parts > MAX_PARTS:
        raise ValueError(Error.PARTS_CANNOT_EXCEED_255)
    if threshold > MAX_THRESHOLD:
        raise ValueError(Error.THRESHOLD_CANNOT_EXCEED_255)
    if threshold < MIN_THRESHOLD:
        raise ValueError(Error.THRESHOLD_MUST_BE_AT_LEAST_2)
    if parts < threshold:
        raise ValueError(Error.PARTS_CANNOT_BE_LESS_THAN_THRESHOLD)
    if not secret:
        raise ValueError(Error.CANNOT_SPLIT_EMPTY_SECRET)
    if len(secret) > MAX_SECRET_SIZE:
        raise ValueError(Error.SECRET_EXCEEDS_MAX_SIZE)


def _generate_x_coordinates(rng: Random) -> list[int]:
    """Generate unique x-coordinates for shares using Fisher-Yates shuffle.

    Args:
        rng: Random number generator.

    Returns:
        List of unique x-coordinates in range [1..255].
    """
    # Generate unique values [0..254] and shuffle
    x_coords: list[int] = list(range(MAX_PARTS))
    rng.shuffle(x_coords)
    return x_coords


def split(
    secret: bytes,
    parts: int,
    threshold: int,
    rng: Random | None = None,
) -> Shares:
    r"""Split an arbitrarily long secret into a number of parts.

    A threshold of which are required to reconstruct the secret.

    Args:
        secret: The secret data to split into shares (max 100MiB).
        parts: The number of shares to create (2-255).
        threshold: The minimum number of shares required to reconstruct (2-255).
        rng: Optional random number generator. Defaults to SystemRandom().

    Returns:
        List of shares as bytearrays. Each share is [y_values..., x_coordinate].

    Security Considerations:
        The default SystemRandom() uses the operating system's cryptographic RNG.
        A predictable custom RNG weakens the secrecy of generated shares; use one
        only for testing, reproducibility, or a carefully designed RNG integration.

        The native Rust backend is not formally verified for constant-time behavior.
        Timing properties can depend on the compiler, processor, and surrounding
        runtime. Python and Rust may retain secret copies; this package does not
        guarantee zeroization. Clear returned share bytearrays after use where
        practical.

        Share size reveals secret length. Information-theoretic security applies to
        secret contents, not metadata. Pad secrets to a fixed size if length must be
        hidden.

        Memory use includes O(secret_length * parts) shares and
        O(secret_length * threshold) random coefficients. The secret limit is 100MiB.
    """
    # Validate all parameters
    _validate_split_params(secret, parts, threshold)

    # Set defaults
    if rng is None:
        rng = SystemRandom()

    # Generate unique x-coordinates for all shares.
    x_coords = _generate_x_coordinates(rng)
    x_values = bytes(x_coords[i] + 1 for i in range(parts))
    degree = threshold - 1
    random_coefficients = rng.randbytes(len(secret) * degree)

    return _native.split(secret, x_values, random_coefficients, threshold)
