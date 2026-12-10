"""Integration checks for the required Rust backend."""

from importlib import import_module
from random import Random
from typing import NoReturn

import pytest

from shamir import combine, split

from tests.python_reference import combine_reference, split_reference


class _TrackingRandom(Random):
    """Record calls made by the public split wrapper."""

    def __init__(self) -> None:
        super().__init__(7)
        self.calls: list[tuple[str, int]] = []

    def shuffle(self, sequence: list[int]) -> None:
        self.calls.append(("shuffle", len(sequence)))
        super().shuffle(sequence)

    def randbytes(self, n: int) -> bytes:
        self.calls.append(("randbytes", n))
        return super().randbytes(n)


def test_native_extension_is_importable() -> None:
    """The package must ship its required native implementation."""
    native = import_module("shamir._native")

    assert native.__name__ == "shamir._native"


def test_split_dispatches_to_native_backend(monkeypatch: pytest.MonkeyPatch) -> None:
    """The public split function must not silently use the Python reference."""
    native = import_module("shamir._native")

    def fail_native(*args: object) -> NoReturn:
        raise RuntimeError("native split was not called")

    monkeypatch.setattr(native, "split", fail_native)

    with pytest.raises(RuntimeError, match="native split was not called"):
        split(b"secret", 2, 2, Random(1))


def test_combine_dispatches_to_native_backend(monkeypatch: pytest.MonkeyPatch) -> None:
    """The public combine function must not silently use the Python reference."""
    native = import_module("shamir._native")

    def fail_native(*args: object) -> NoReturn:
        raise RuntimeError("native combine was not called")

    monkeypatch.setattr(native, "combine", fail_native)
    shares = split_reference(b"secret", 2, 2, Random(1))

    with pytest.raises(RuntimeError, match="native combine was not called"):
        combine(shares)


@pytest.mark.parametrize(
    ("secret", "parts", "threshold"),
    [
        (b"\x00", 2, 2),
        (b"\x00\x01\x7f\x80\xff", 5, 3),
        (bytes(range(16)), 9, 2),
        (b"\x00\xff", 5, 5),
    ],
)
def test_split_matches_python_reference(
    secret: bytes,
    parts: int,
    threshold: int,
) -> None:
    """Rust shares must match historical output for the same RNG stream."""
    actual = split(secret, parts, threshold, Random(12345))
    expected = split_reference(secret, parts, threshold, Random(12345))

    assert actual == expected
    assert all(type(part) is bytearray for part in actual)


def test_split_matches_historical_seeded_vector() -> None:
    """A fixed vector protects cross-version seeded RNG compatibility."""
    actual = split(b"\x00\x01\x7f\x80\xff", 5, 3, Random(12345))

    assert [part.hex() for part in actual] == [
        "e23cf7bfb624",
        "c07919c48c4f",
        "a47d944cc74b",
        "9ad3cf8a09f4",
        "2a8da0adc421",
    ]


def test_split_preserves_python_rng_call_order_and_size() -> None:
    """Use the caller RNG once for coordinates and once for coefficients."""
    rng = _TrackingRandom()

    actual = split(b"secret", 5, 3, rng)

    assert rng.calls == [("shuffle", 255), ("randbytes", 12)]
    assert actual == split_reference(b"secret", 5, 3, Random(7))


def test_combine_matches_python_reference_for_reordered_shares() -> None:
    """Native reconstruction must preserve interpolation for arbitrary order."""
    shares = split_reference(bytes(range(32)), 5, 3, Random(99))
    selected = [shares[4], shares[1], shares[3]]

    assert combine(selected) == combine_reference(selected)
    assert combine(selected) == bytearray(range(32))
    assert type(combine(selected)) is bytearray


def test_combine_accepts_bytes_shares() -> None:
    """Accept immutable shares as the previous Python implementation did."""
    shares = split_reference(b"secret", 3, 2, Random(7))
    immutable_shares = [bytes(share) for share in shares]

    assert combine(immutable_shares) == bytearray(b"secret")
