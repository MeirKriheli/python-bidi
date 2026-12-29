#!/usr/bin/env python3
"""Download and extract a pinned PyPy interpreter for CI builds."""

from __future__ import annotations

import argparse
import hashlib
import os
import platform
import shutil
import sys
import tarfile
import tempfile
import urllib.request
import zipfile
from pathlib import Path

# Official PyPy releases and their SHA-256 digests. Keep these pinned so CI
# builds are reproducible and a compromised download cannot be used silently.
ARCHIVES = {
    ("8.0.1", "3.11", "linux-x86_64"): (
        "pypy3.11-v8.0.1-linux64.tar.gz",
        "706965bcf372752ba69dafd59d860e51bc2fadbb0f8a47cec3426125d7058ceb",
    ),
    ("8.0.1", "3.11", "macos-x86_64"): (
        "pypy3.11-v8.0.1-macos_x86_64.tar.gz",
        "6d64709b5488d5114c137ab542c857e6ab4ca165d3aea2e5a7c3c6fe6dc34b18",
    ),
    ("8.0.1", "3.11", "macos-arm64"): (
        "pypy3.11-v8.0.1-macos_arm64.tar.gz",
        "b839268a9eaf41d28e4dc0be20f2201e18121b31dc9ebc8bc19d140d9d34bc6c",
    ),
    ("8.0.1", "3.11", "windows-x64"): (
        "pypy3.11-v8.0.1-win64.zip",
        "cba5f9e9543c679ea5d31b6c81b7a6667d836e3c18bf3eb6cb8c72147f829896",
    ),
    ("8.0.1", "3.12", "linux-x86_64"): (
        "pypy3.12-v8.0.1-linux64.tar.gz",
        "aeed27797777296d9c94e53bdfa608804696dbd4ff9f2213003cce064ee46ef8",
    ),
    ("8.0.1", "3.12", "macos-x86_64"): (
        "pypy3.12-v8.0.1-macos_x86_64.tar.gz",
        "b0b9c68d6a8318957186cd69dd2f4020fc4184c9a844619aa7747e1cc5a700a5",
    ),
    ("8.0.1", "3.12", "macos-arm64"): (
        "pypy3.12-v8.0.1-macos_arm64.tar.gz",
        "c10baeae4a61063a1183c4ee4e8324765ba736a3980323654efb31e79f1514db",
    ),
    ("8.0.1", "3.12", "windows-x64"): (
        "pypy3.12-v8.0.1-win64.zip",
        "225aa62deed1a624c86d5ffd03cc34615ff927b095d8508ad82593ee23ddce91",
    ),
    ("8.1.1", "3.12", "linux-x86_64"): (
        "pypy3.12-v8.1.1-linux64.tar.gz",
        "19c877d8afcdf15bd7a05cb757ed7a8ad78a2f974cbbef942c3fc7b1c8586b99",
    ),
    ("8.1.1", "3.12", "macos-x86_64"): (
        "pypy3.12-v8.1.1-macos_x86_64.tar.gz",
        "970be853cbafa76d7218a929ef8e7997a1852ab8578ee0f2d9cacbe01cc4015e",
    ),
    ("8.1.1", "3.12", "macos-arm64"): (
        "pypy3.12-v8.1.1-macos_arm64.tar.gz",
        "4c736b9d1e72084da2ccbd2c2bc934c808d40968fef79ef6638f4aa52472acdd",
    ),
    ("8.1.1", "3.12", "windows-x64"): (
        "pypy3.12-v8.1.1-win64.zip",
        "39b99a9d44966eb7e3daddb62263667d36015d8a6cb781f66a98e9e5c6791db7",
    ),
}

BASE_URL = "https://downloads.python.org/pypy/"


def detect_platform() -> str:
    machine = platform.machine().lower()
    if sys.platform.startswith("linux") and machine in {"x86_64", "amd64"}:
        return "linux-x86_64"
    if sys.platform == "darwin":
        if machine in {"x86_64", "amd64"}:
            return "macos-x86_64"
        if machine in {"arm64", "aarch64"}:
            return "macos-arm64"
    if sys.platform in {"win32", "cygwin"} and machine in {"amd64", "x86_64"}:
        return "windows-x64"
    raise SystemExit(f"unsupported platform: {sys.platform} {machine}")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def find_executable(root: Path, python_version: str, windows: bool) -> Path | None:
    suffix = ".exe" if windows else ""
    expected = f"pypy{python_version}{suffix}"
    matches = [
        path
        for path in root.rglob(expected)
        if path.is_file()
    ]
    return min(matches, key=lambda path: len(path.parts)) if matches else None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pypy-version", required=True)
    parser.add_argument("--python-version", required=True)
    parser.add_argument("--platform", help="override detected platform key")
    parser.add_argument("--dest", type=Path)
    args = parser.parse_args()

    platform_key = args.platform or detect_platform()
    key = (args.pypy_version, args.python_version, platform_key)
    try:
        filename, expected_hash = ARCHIVES[key]
    except KeyError:
        raise SystemExit(f"no pinned PyPy archive for {key}") from None

    dest = args.dest or Path(
        os.environ.get("RUNNER_TEMP", tempfile.gettempdir())
    ) / "pypy"
    target = dest / f"pypy-{args.pypy_version}-py{args.python_version}"
    windows = platform_key.startswith("windows-")

    executable = find_executable(target, args.python_version, windows)
    if executable is None:
        if target.exists():
            shutil.rmtree(target)
        target.mkdir(parents=True, exist_ok=True)
        archive_path = dest / filename
        dest.mkdir(parents=True, exist_ok=True)

        print(f"Downloading {filename}", file=sys.stderr)
        request = urllib.request.Request(
            BASE_URL + filename, headers={"User-Agent": "python-bidi-ci"}
        )
        with urllib.request.urlopen(request) as response, archive_path.open("wb") as out:
            shutil.copyfileobj(response, out)

        actual_hash = sha256_file(archive_path)
        if actual_hash != expected_hash:
            archive_path.unlink(missing_ok=True)
            raise SystemExit(
                f"SHA-256 mismatch for {filename}: "
                f"expected {expected_hash}, got {actual_hash}"
            )

        if filename.endswith(".zip"):
            with zipfile.ZipFile(archive_path) as archive:
                archive.extractall(target)
        else:
            with tarfile.open(archive_path, "r:gz") as archive:
                try:
                    archive.extractall(target, filter="data")
                except TypeError:  # pragma: no cover - Python < 3.12
                    archive.extractall(target)
        archive_path.unlink(missing_ok=True)

        executable = find_executable(target, args.python_version, windows)
        if executable is None:
            raise SystemExit(
                f"could not find pypy{args.python_version} in {target}"
            )

    if not windows:
        executable.chmod(executable.stat().st_mode | 0o111)
        print(executable.resolve())
    else:
        print(executable.resolve().as_posix())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
