#!/usr/bin/env python3
"""Resolve and validate the canonical Petrel pin from Package.resolved and Package.swift."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

EXPECTED_PETREL_LOCATIONS = {
    "https://github.com/joshlacal/Petrel.git",
    "https://github.com/joshlacal/Petrel",
}
HEX_SHA_RE = re.compile(r"^[0-9a-f]{40}$")
SEMVER_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
UNCONDITIONAL_PATH_DEP_RE = re.compile(r'\.package\(\s*path:\s*"')
PETREL_REV_OR_BRANCH_RE = re.compile(
    r'url:\s*"https://github\.com/joshlacal/Petrel(?:\.git)?",\s*(?:revision|branch):',
    re.DOTALL,
)
PETREL_VERSION_REQ_RE = re.compile(
    r'url:\s*"https://github\.com/joshlacal/Petrel(?:\.git)?",\s*'
    r'(?P<kind>\.upToNextMinor\(from:|\.upToNextMajor\(from:|from:|exact:)\s*"(?P<version>\d+\.\d+\.\d+)"',
    re.DOTALL,
)


def parse_semver(raw: str) -> tuple[int, int, int]:
    match = SEMVER_RE.fullmatch(raw.strip())
    if not match:
        raise ValueError(f"Expected X.Y.Z semantic version, got {raw!r}")
    return int(match.group(1)), int(match.group(2)), int(match.group(3))


def version_satisfies_requirement(
    resolved: tuple[int, int, int], kind: str, declared: tuple[int, int, int]
) -> bool:
    if kind == "exact:":
        return resolved == declared
    if kind == ".upToNextMinor(from:":
        upper = (declared[0], declared[1] + 1, 0)
        return declared <= resolved < upper
    if kind in {"from:", ".upToNextMajor(from:"}:
        upper = (declared[0] + 1, 0, 0)
        return declared <= resolved < upper
    raise ValueError(f"Unsupported Petrel requirement kind: {kind!r}")


def resolve_petrel_pin(repo_root: Path) -> dict[str, str]:
    resolved_path = repo_root / "Package.resolved"
    manifest_path = repo_root / "Package.swift"

    if not resolved_path.is_file():
        raise ValueError(f"Missing Package.resolved at {resolved_path}")
    if not manifest_path.is_file():
        raise ValueError(f"Missing Package.swift at {manifest_path}")

    data = json.loads(resolved_path.read_text(encoding="utf-8"))
    pins = [
        pin
        for pin in data.get("pins", [])
        if pin.get("identity") == "petrel"
        and pin.get("location") in EXPECTED_PETREL_LOCATIONS
    ]
    if len(pins) != 1:
        raise ValueError(
            f"Expected exactly 1 Petrel pin in {resolved_path}, found {len(pins)}"
        )

    state = pins[0].get("state") or {}
    revision = str(state.get("revision") or "")
    version = str(state.get("version") or "")

    if not HEX_SHA_RE.fullmatch(revision):
        raise ValueError(f"Invalid Petrel revision SHA in Package.resolved: {revision!r}")
    resolved_semver = parse_semver(version)

    manifest = manifest_path.read_text(encoding="utf-8")
    bad_paths = UNCONDITIONAL_PATH_DEP_RE.findall(manifest)
    if bad_paths:
        raise ValueError(f"Unconditional path dependencies found in Package.swift: {bad_paths}")
    if PETREL_REV_OR_BRANCH_RE.search(manifest):
        raise ValueError("Package.swift must not pin Petrel by revision or branch.")

    req_match = PETREL_VERSION_REQ_RE.search(manifest)
    if not req_match:
        raise ValueError(
            "Package.swift must declare a semantic version requirement for https://github.com/joshlacal/Petrel.git"
        )

    req_kind = req_match.group("kind")
    declared_version = req_match.group("version")
    declared_semver = parse_semver(declared_version)

    if not version_satisfies_requirement(resolved_semver, req_kind, declared_semver):
        raise ValueError(
            f"Package.resolved Petrel version {version} does not satisfy "
            f"Package.swift requirement {req_kind} {declared_version!r}"
        )

    return {
        "revision": revision,
        "version": version,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repo",
        default=".",
        help="Path to the PetrelCatbird repository root (default: .)",
    )
    parser.add_argument(
        "--github-output",
        default=None,
        help="Optional path to $GITHUB_OUTPUT to write revision and version outputs",
    )
    args = parser.parse_args(argv)

    result = resolve_petrel_pin(Path(args.repo).resolve())

    if args.github_output:
        with Path(args.github_output).open("a", encoding="utf-8") as fh:
            fh.write(f"revision={result['revision']}\n")
            fh.write(f"version={result['version']}\n")

    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(1)
