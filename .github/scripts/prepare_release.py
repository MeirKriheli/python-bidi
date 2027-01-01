#!/usr/bin/env python3
"""Prepare checksums, SBOMs, and a provenance manifest for a release."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - Python < 3.11
    tomllib = None


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def extract_wheel_sbom(wheel: Path, out_dir: Path) -> Path:
    with zipfile.ZipFile(wheel) as archive:
        members = sorted(
            name
            for name in archive.namelist()
            if name.endswith(".cyclonedx.json")
            and ".dist-info/sboms/" in name
        )
        if not members:
            raise SystemExit(f"no embedded CycloneDX SBOM found in {wheel.name}")
        sbom_member = members[0]
        sbom_path = out_dir / f"{wheel.name}.cdx.json"
        sbom_path.write_bytes(archive.read(sbom_member))
    return sbom_path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("dist", type=Path, help="directory containing release files")
    args = parser.parse_args()

    dist: Path = args.dist
    if not dist.is_dir():
        raise SystemExit(f"dist directory not found: {dist}")

    root = Path(__file__).resolve().parents[2]
    generated = {"SHA256SUMS", "release-manifest.json"}
    sbom_dir = dist / "sboms"
    sbom_dir.mkdir(exist_ok=True)

    distributions = sorted(
        p
        for p in dist.iterdir()
        if p.is_file()
        and p.name not in generated
        and not p.name.endswith(".cdx.json")
        and p.suffix in {".whl", ".gz", ".zip"}
    )
    if not distributions:
        raise SystemExit(f"no distribution files found in {dist}")

    files = []
    sboms = {}
    for path in distributions:
        digest = sha256_file(path)
        entry = {
            "name": path.name,
            "size": path.stat().st_size,
            "sha256": digest,
        }
        if path.suffix == ".whl":
            sbom_path = extract_wheel_sbom(path, sbom_dir)
            relative_sbom = sbom_path.relative_to(dist).as_posix()
            entry["sbom"] = relative_sbom
            sboms[path.name] = relative_sbom
        files.append(entry)

    checksum_lines = [f"{entry['sha256']}  {entry['name']}" for entry in files]
    (dist / "SHA256SUMS").write_text("\n".join(checksum_lines) + "\n")

    project = {}
    if tomllib is not None:
        pyproject_path = root / "pyproject.toml"
        if pyproject_path.exists():
            with pyproject_path.open("rb") as f:
                data = tomllib.load(f)
            project = data.get("project", {})

    source_files = [
        "Cargo.lock",
        "Cargo.toml",
        "pyproject.toml",
        ".github/workflows/CI.yml",
    ]
    source = {}
    for relative in source_files:
        path = root / relative
        if path.exists():
            source[relative] = {
                "sha256": sha256_file(path),
            }

    server = os.environ.get("GITHUB_SERVER_URL", "https://github.com")
    repository = os.environ.get("GITHUB_REPOSITORY", "")
    run_id = os.environ.get("GITHUB_RUN_ID", "")
    run_attempt = os.environ.get("GITHUB_RUN_ATTEMPT", "")
    workflow_run = (
        f"{server}/{repository}/actions/runs/{run_id}" if repository and run_id else None
    )

    manifest = {
        "schema_version": 1,
        "project": project.get("name", "python-bidi"),
        "version": project.get("version"),
        "tag": os.environ.get("GITHUB_REF_NAME"),
        "commit": os.environ.get("GITHUB_SHA"),
        "workflow": os.environ.get("GITHUB_WORKFLOW"),
        "workflow_run": workflow_run,
        "workflow_run_attempt": run_attempt or None,
        "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "source_files": source,
        "files": files,
        "sboms": sboms,
    }
    (dist / "release-manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    )

    print(f"prepared {len(files)} distributions and {len(sboms)} SBOMs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
