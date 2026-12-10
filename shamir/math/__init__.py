# Copyright (c) 2022 Reid Hochstedler
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Math utility functions in GF(2^8)."""

from .tables import INVERSE_TABLE

__all__: list[str] = ["add", "div", "inverse", "mul"]


def add(a: int, b: int) -> int:
    """Combine two numbers in GF(2^8).

    Returns:
        The sum of ``a`` and ``b`` in GF(2^8).
    """
    return a ^ b


def div(a: int, b: int) -> int:
    """Divide two numbers in GF(2^8) using multiplication and table lookup.

    Args:
        a: Dividend (0-255)
        b: Divisor (1-255, must not be zero)

    Returns:
        Quotient a/b in GF(256), or 0 if a==0

    Raises:
        ZeroDivisionError: If b == 0.

    Note:
        This Python implementation has no constant-time guarantee. The
        inverse-table lookup can depend on the divisor.
    """
    # Division by zero is undefined in GF(256).
    if b == 0:
        raise ZeroDivisionError

    result = mul(a, inverse(b))

    # Return zero when the dividend is zero without changing the field result.
    a_nonzero_mask = -(((a | -a) >> 7) & 1) & 0xFF
    return result & a_nonzero_mask


def inverse(a: int) -> int:
    """Calculate the multiplicative inverse of a number in GF(2^8).

    Uses a pre-computed lookup table for O(1) performance. Lookup timing can
    depend on the input, so this function has no constant-time guarantee.

    Args:
        a: Value to invert (1-255). Must not be zero.

    Returns:
        The multiplicative inverse such that mul(a, inverse(a)) = 1.

    Raises:
        ArithmeticError: If a == 0 (zero has no multiplicative inverse).
    """
    if a == 0:
        errmsg = "No multiplicative inverse for zero in GF(256)"
        raise ArithmeticError(errmsg)

    return INVERSE_TABLE[a]


def mul(a: int, b: int) -> int:
    """Multiply two numbers in GF(2^8) with eight bit steps.

    Returns:
        The product of ``a`` and ``b`` in GF(2^8).

    Note:
        This Python implementation has no constant-time guarantee.
    """
    result: int = 0

    # Process each bit of b from MSB to LSB.
    for _ in range(8):
        # Shift and reduce.
        high_bit = (result >> 7) & 1
        result = ((result << 1) ^ (0x1B * high_bit)) & 0xFF

        # Select a based on the MSB of b.
        result ^= a * ((b >> 7) & 1)
        b = (b << 1) & 0xFF

    return result
