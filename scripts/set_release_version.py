# Copyright (c) 2026 Reid Hochstedler
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Set Cargo package metadata from a stable GitHub release tag."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Final

_PACKAGE_NAME: Final[str] = "horcrux"
_CARGO_LOCK_MISMATCH: Final[str] = "Cargo.lock does not match Cargo.toml"
_INVALID_RELEASE_TAG: Final[str] = "Release tag must use vMAJOR.MINOR.PATCH"
_MISSING_PACKAGE_SECTION: Final[str] = "Cargo.toml has no [package] section"
_INVALID_PACKAGE_METADATA: Final[str] = "Cargo.toml package metadata is invalid"
_RELEASE_TAG: Final[re.Pattern[str]] = re.compile(
    r"v(?P<version>(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*))\Z",
)
_PACKAGE_SECTION: Final[re.Pattern[str]] = re.compile(
    r"(?ms)^\[package\][ \t]*\n(?P<body>.*?)(?=^\[|\Z)",
)
_PACKAGE_NAME_LINE: Final[re.Pattern[str]] = re.compile(
    r'(?m)^[ \t]*name[ \t]*=[ \t]*"([^"]+)"[ \t]*$',
)
_VERSION_LINE: Final[re.Pattern[str]] = re.compile(
    r'(?m)^(?P<prefix>[ \t]*version[ \t]*=[ \t]*")'
    r'(?P<version>[^"]+)'
    r'(?P<suffix>"[ \t]*(?:#.*)?$)',
)
_LOCK_PACKAGE: Final[re.Pattern[str]] = re.compile(
    r'(?m)^[ \t]*name[ \t]*=[ \t]*"([^"]+)"[ \t]*$',
)


def _replace_version_line(text: str, current: str, new: str) -> str:
    matches = list(_VERSION_LINE.finditer(text))
    if len(matches) != 1 or matches[0].group("version") != current:
        raise ValueError(_CARGO_LOCK_MISMATCH)

    match = matches[0]
    return (
        text[: match.start()]
        + match.group("prefix")
        + new
        + match.group("suffix")
        + text[match.end() :]
    )


def _update_lockfile(text: str, current: str, new: str) -> str:
    sections = re.split(r"(?m)(?=^\[\[package\]\][ \t]*$)", text)
    matching_sections = [
        index
        for index, section in enumerate(sections)
        if any(
            match.group(1) == _PACKAGE_NAME for match in _LOCK_PACKAGE.finditer(section)
        )
    ]
    if len(matching_sections) != 1:
        raise ValueError(_CARGO_LOCK_MISMATCH)

    index = matching_sections[0]
    sections[index] = _replace_version_line(sections[index], current, new)
    return "".join(sections)


def set_release_version(release_tag: str, manifest_path: Path) -> str:
    """Set the Cargo manifest and lockfile version from ``vMAJOR.MINOR.PATCH``.

    Args:
        release_tag: Stable Git tag such as ``v1.3.2``.
        manifest_path: Path to the Rust package's ``Cargo.toml``.

    Returns:
        The Cargo version without the leading ``v``.

    Raises:
        ValueError: If the tag or Cargo metadata is invalid or inconsistent.
    """
    tag_match = _RELEASE_TAG.fullmatch(release_tag)
    if tag_match is None:
        raise ValueError(_INVALID_RELEASE_TAG)
    new_version = tag_match.group("version")

    manifest_text = manifest_path.read_text(encoding="utf-8")
    package_section = _PACKAGE_SECTION.search(manifest_text)
    if package_section is None:
        raise ValueError(_MISSING_PACKAGE_SECTION)

    body = package_section.group("body")
    names = list(_PACKAGE_NAME_LINE.finditer(body))
    versions = list(_VERSION_LINE.finditer(body))
    if len(names) != 1 or names[0].group(1) != _PACKAGE_NAME or len(versions) != 1:
        raise ValueError(_INVALID_PACKAGE_METADATA)

    current_version = versions[0].group("version")
    lock_path = manifest_path.with_name("Cargo.lock")
    lock_text = lock_path.read_text(encoding="utf-8")
    updated_lock = _update_lockfile(lock_text, current_version, new_version)

    updated_body = _replace_version_line(body, current_version, new_version)
    updated_manifest = (
        manifest_text[: package_section.start("body")]
        + updated_body
        + manifest_text[package_section.end("body") :]
    )
    manifest_path.write_text(updated_manifest, encoding="utf-8")
    lock_path.write_text(updated_lock, encoding="utf-8")
    return new_version


def main() -> int:
    """Run the release version update command.

    Returns:
        Zero after printing the updated version.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release_tag")
    parser.add_argument(
        "--manifest",
        type=Path,
        default=Path("rust/Cargo.toml"),
    )
    args = parser.parse_args()

    try:
        version = set_release_version(args.release_tag, args.manifest)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    sys.stdout.write(f"{version}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
