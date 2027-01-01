#!/usr/bin/env python3
"""Verify LICENSE-THIRD-PARTY.yml matches Cargo.lock package versions."""

from __future__ import annotations

import re
import sys
import tomllib
from pathlib import Path


def parse_lock(path: Path) -> dict[str, str]:
    data = tomllib.loads(path.read_text())
    packages = {}
    for package in data.get("package", []):
        if "source" not in package:
            continue
        packages[package["name"]] = package["version"]
    return packages


def parse_notice(path: Path) -> dict[str, str]:
    packages: dict[str, str] = {}
    current_name = None
    for line in path.read_text().splitlines():
        name_match = re.match(r"^\s*-\s*package_name:\s*(\S+)\s*$", line)
        if name_match:
            current_name = name_match.group(1)
            continue
        version_match = re.match(r"^\s*package_version:\s*(\S+)\s*$", line)
        if version_match and current_name is not None:
            packages[current_name] = version_match.group(1)
            current_name = None
    return packages


def main() -> int:
    root = Path(__file__).resolve().parents[2]
    locked = parse_lock(root / "Cargo.lock")
    noticed = parse_notice(root / "LICENSE-THIRD-PARTY.yml")

    problems = []
    for name, version in sorted(locked.items()):
        if name not in noticed:
            problems.append(f"missing from notice: {name} {version}")
        elif noticed[name] != version:
            problems.append(
                f"version mismatch for {name}: Cargo.lock={version}, notice={noticed[name]}"
            )
    for name, version in sorted(noticed.items()):
        if name not in locked:
            problems.append(f"extra in notice (not in Cargo.lock): {name} {version}")

    if problems:
        print("LICENSE-THIRD-PARTY.yml is out of sync with Cargo.lock:", file=sys.stderr)
        for problem in problems:
            print(f"  - {problem}", file=sys.stderr)
        return 1

    print(f"LICENSE-THIRD-PARTY.yml matches {len(locked)} Cargo.lock packages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
