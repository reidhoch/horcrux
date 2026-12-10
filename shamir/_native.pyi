# Copyright (c) 2026 Reid Hochstedler
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

def split(
    secret: bytes,
    x_values: bytes,
    random_coefficients: bytes,
    threshold: int,
) -> list[bytearray]: ...
def combine(parts: list[bytearray], x_samples: bytes) -> bytearray: ...
