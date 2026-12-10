"""Test-only copy of the original Python split/combine implementation."""

from random import Random

from shamir.math import add, div, mul
from shamir.utils import Polynomial


def split_reference(
    secret: bytes,
    parts: int,
    threshold: int,
    rng: Random,
) -> list[bytearray]:
    """Split with the pre-Rust Python algorithm for parity checks."""
    x_coords = list(range(255))
    rng.shuffle(x_coords)
    output = [bytearray(len(secret) + 1) for _ in range(parts)]
    x_values = bytearray(x_coords[index] + 1 for index in range(parts))

    degree = threshold - 1
    all_random_coeffs = bytearray(rng.randbytes(len(secret) * degree))
    for index, value in enumerate(secret):
        coeff_start = index * degree
        coeff_end = coeff_start + degree
        polynomial = Polynomial._from_coefficients(
            value,
            all_random_coeffs[coeff_start:coeff_end],
        )
        for part_index in range(parts):
            output[part_index][index] = polynomial.evaluate(x_values[part_index])

    for part_index in range(parts):
        output[part_index][-1] = x_values[part_index]
    return output


def combine_reference(parts: list[bytearray]) -> bytearray:
    """Combine valid shares with the pre-Rust Python algorithm."""
    x_samples = bytearray(part[-1] for part in parts)
    basis_values = bytearray(len(parts))
    for index, sample in enumerate(x_samples):
        basis = 1
        for other_index, other_sample in enumerate(x_samples):
            if index != other_index:
                term = div(other_sample, add(sample, other_sample))
                basis = mul(basis, term)
        basis_values[index] = basis

    secret = bytearray(len(parts[0]) - 1)
    for byte_index in range(len(secret)):
        result = 0
        for part_index, part in enumerate(parts):
            result = add(result, mul(part[byte_index], basis_values[part_index]))
        secret[byte_index] = result
    return secret
