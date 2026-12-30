#!/usr/bin/env python3
"""Detect which PetrelCatbird CI job groups are affected by changed files.

Replaces workflow-level `pull_request.paths` filters across Swift, Rust,
Kotlin, Codegen, and Dependency Security workflows so `.github/workflows/ci-gate.yml`
always runs and emits a required `CI Gate` status check while skipping
unaffected jobs (especially `xcode-27` on non-Swift pull requests).

Outputs written to $GITHUB_OUTPUT (or stdout when unset):
  swift=true|false
  scripts=true|false
  rust=true|false
  kotlin=true|false
  codegen=true|false
  dependency_security=true|false
"""

from __future__ import annotations

import os
import pathlib
import re
import subprocess
import sys

ZERO_SHA = "0000000000000000000000000000000000000000"

PATH_FILTERS: dict[str, tuple[str, ...]] = {
    "swift": (
        "Sources/**",
        "Tests/**",
        "Package.swift",
        "Package.resolved",
        "manifests/**",
        "lexicons/**",
        ".swiftlint.yml",
        ".swiftlint-budget.json",
        ".swiftformat",
        "Scripts/install-swiftlint.sh",
        "Scripts/install-swiftformat.sh",
        "Scripts/run-swiftlint.sh",
        "Scripts/run-swiftformat.sh",
        "Scripts/check-swiftlint-baseline.py",
        "Scripts/check-swiftlint-budget-ratchet.sh",
        "Scripts/resolve-petrel-pin.py",
        "Scripts/tests/test_check_swiftlint_baseline.py",
        "Scripts/tests/test_resolve_petrel_pin.py",
        "Scripts/tests/test_runner_scripts.py",
        ".github/actions/resolve-petrel-pin/**",
        ".github/workflows/ci-gate.yml",
    ),
    "scripts": (
        "Scripts/detect-ci-changes.py",
        "Scripts/apply-main-ruleset.py",
        "Scripts/tests/**",
        ".github/rulesets/main.json",
    ),
    "rust": (
        "rust/**",
        "manifests/**",
        "lexicons/**",
        "Package.swift",
        "Package.resolved",
        "Scripts/resolve-petrel-pin.py",
        ".github/actions/resolve-petrel-pin/**",
        ".github/workflows/ci-gate.yml",
    ),
    "kotlin": (
        "kotlin/**",
        "manifests/**",
        "lexicons/**",
        "Package.swift",
        "Package.resolved",
        "Scripts/resolve-petrel-pin.py",
        ".github/actions/resolve-petrel-pin/**",
        ".github/workflows/ci-gate.yml",
    ),
    "codegen": (
        "lexicons/**",
        "manifests/**",
        "Sources/**",
        "kotlin/**",
        "rust/**",
        "Package.swift",
        "Package.resolved",
        "Scripts/resolve-petrel-pin.py",
        ".github/actions/resolve-petrel-pin/**",
        ".github/workflows/ci-gate.yml",
    ),
    "dependency_security": (
        "**/Package.swift",
        "**/Package.resolved",
        "**/package.json",
        "**/package-lock.json",
        "**/build.gradle.kts",
        "**/settings.gradle.kts",
        "**/gradle.lockfile",
        "**/Cargo.toml",
        "**/Cargo.lock",
        "osv-scanner.toml",
        ".github/workflows/dependency-security.yml",
        ".github/workflows/ci-gate.yml",
    ),
}


def glob_to_regex(pattern: str) -> re.Pattern[str]:
    """Translate a GitHub Actions path glob into a compiled regular expression."""
    pattern = pattern.lstrip("/")
    parts: list[str] = ["^"]
    idx = 0
    length = len(pattern)
    while idx < length:
        if pattern.startswith("**/", idx):
            parts.append("(?:.*/)?")
            idx += 3
        elif pattern.startswith("/**", idx):
            parts.append("(?:/.*)?")
            idx += 3
        elif pattern.startswith("**", idx):
            parts.append(".*")
            idx += 2
        elif pattern[idx] == "*":
            parts.append("[^/]*")
            idx += 1
        elif pattern[idx] == "?":
            parts.append("[^/]")
            idx += 1
        else:
            parts.append(re.escape(pattern[idx]))
            idx += 1
    parts.append("$")
    return re.compile("".join(parts))


COMPILED_FILTERS: dict[str, tuple[re.Pattern[str], ...]] = {
    name: tuple(glob_to_regex(pattern) for pattern in patterns)
    for name, patterns in PATH_FILTERS.items()
}


def normalize_path(path: str) -> str:
    normalized = path.replace("\\", "/")
    while normalized.startswith("./"):
        normalized = normalized[2:]
    return normalized


def evaluate_paths(changed_files: list[str]) -> dict[str, bool]:
    normalized = [normalize_path(path) for path in changed_files]
    return {
        name: any(
            regex.fullmatch(path) is not None
            for path in normalized
            for regex in regexes
        )
        for name, regexes in COMPILED_FILTERS.items()
    }


def all_true() -> dict[str, bool]:
    return {name: True for name in PATH_FILTERS}


def _git(*args: str, cwd: pathlib.Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=cwd,
        check=False,
        text=True,
        capture_output=True,
    )


def resolve_base_ref(
    event_name: str,
    event_base_sha: str,
    before_sha: str,
    cwd: pathlib.Path | None = None,
) -> str | None:
    if event_name == "pull_request":
        if _git("rev-parse", "-q", "--verify", "HEAD^2^{commit}", cwd=cwd).returncode == 0:
            res = _git("rev-parse", "HEAD^1", cwd=cwd)
            if res.returncode == 0 and res.stdout.strip():
                return res.stdout.strip()
        if event_base_sha and event_base_sha != ZERO_SHA:
            if _git("cat-file", "-e", f"{event_base_sha}^{{commit}}", cwd=cwd).returncode == 0:
                res = _git("merge-base", event_base_sha, "HEAD", cwd=cwd)
                if res.returncode == 0 and res.stdout.strip():
                    return res.stdout.strip()
        return None

    if event_name == "push" and before_sha and before_sha != ZERO_SHA:
        if _git("cat-file", "-e", f"{before_sha}^{{commit}}", cwd=cwd).returncode == 0:
            return before_sha

    return None


def list_changed_files(base_ref: str, cwd: pathlib.Path | None = None) -> list[str] | None:
    res = _git("diff", "--name-only", "--no-renames", "-z", base_ref, "HEAD", cwd=cwd)
    if res.returncode != 0:
        return None
    return [entry for entry in res.stdout.split("\0") if entry]


def detect_changes(
    event_name: str,
    event_base_sha: str = "",
    before_sha: str = "",
    ref_type: str = "",
    cwd: pathlib.Path | None = None,
) -> tuple[dict[str, bool], list[str] | None]:
    if event_name == "workflow_dispatch" or ref_type == "tag":
        return all_true(), None

    if event_name not in ("pull_request", "push"):
        return all_true(), None

    base_ref = resolve_base_ref(event_name, event_base_sha, before_sha, cwd=cwd)
    if not base_ref:
        print(
            f"::warning::Could not resolve base commit for event '{event_name}'; enabling all CI groups.",
            file=sys.stderr,
        )
        return all_true(), None

    changed_files = list_changed_files(base_ref, cwd=cwd)
    if changed_files is None:
        print(
            "::warning::git diff failed; enabling all CI groups.",
            file=sys.stderr,
        )
        return all_true(), None

    return evaluate_paths(changed_files), changed_files


def write_outputs(outputs: dict[str, bool], github_output: str | None) -> None:
    lines = [f"{key}={'true' if value else 'false'}" for key, value in outputs.items()]
    if github_output:
        with open(github_output, "a", encoding="utf-8") as handle:
            for line in lines:
                handle.write(f"{line}\n")
    for line in lines:
        print(line)


def main() -> int:
    event_name = os.environ.get("EVENT_NAME", "").strip()
    event_base_sha = os.environ.get("EVENT_BASE_SHA", "").strip()
    before_sha = os.environ.get("BEFORE_SHA", "").strip()
    ref_type = os.environ.get("GITHUB_REF_TYPE", "").strip()
    github_output = os.environ.get("GITHUB_OUTPUT")

    outputs, changed_files = detect_changes(
        event_name=event_name,
        event_base_sha=event_base_sha,
        before_sha=before_sha,
        ref_type=ref_type,
    )
    if changed_files is not None:
        print(f"Evaluated {len(changed_files)} changed file(s) for event '{event_name}'.")
    else:
        print(f"Running full CI matrix for event '{event_name or 'unknown'}'.")

    write_outputs(outputs, github_output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
