"""Unit tests for Scripts/check-swiftlint-baseline.py."""

from __future__ import annotations

import importlib.util
import json
import pathlib
import subprocess
import sys
import tempfile
import time
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPT_PATH = REPO_ROOT / "Scripts" / "check-swiftlint-baseline.py"
REAL_BUDGET = REPO_ROOT / ".swiftlint-budget.json"

SPEC = importlib.util.spec_from_file_location("check_swiftlint_baseline", SCRIPT_PATH)
assert SPEC and SPEC.loader
RATCHET = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = RATCHET
SPEC.loader.exec_module(RATCHET)


def make_baseline_entry(file_path: str, rule_id: str, line: int = 1) -> dict:
    return {
        "text": "let example = 1",
        "violation": {
            "location": {
                "file": file_path,
                "line": line,
                "character": 1,
            },
            "ruleIdentifier": rule_id,
            "severity": "warning",
            "reason": f"Simulated {rule_id}",
        },
    }


def make_budget(files: dict[str, dict[str, int]]) -> dict:
    return {"files": files, "schemaVersion": 1}


def make_report_entry(
    file_path: str,
    rule_id: str,
    line: int = 1,
    character: int | None = 1,
    reason: str | None = None,
) -> dict:
    return {
        "file": file_path,
        "rule_id": rule_id,
        "line": line,
        "character": character,
        "severity": "Warning",
        "reason": reason if reason is not None else f"Simulated {rule_id}",
    }


class SwiftLintBudgetCheckerTests(unittest.TestCase):
    def _write_json(self, directory: pathlib.Path, name: str, payload: object) -> pathlib.Path:
        path = directory / name
        path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return path

    def _run_cli(self, *args: str, stdin_text: str | None = None) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT_PATH), *args],
            input=stdin_text,
            text=True,
            capture_output=True,
        )

    def test_diff_budgets_equal_and_legacy_migration_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp)
            legacy = [
                make_baseline_entry("Sources/PetrelCatbird/Support/A.swift", "identifier_name", line=10),
                make_baseline_entry("Sources/PetrelCatbird/Support/A.swift", "identifier_name", line=20),
                make_baseline_entry("Sources/PetrelCatbird/Support/B.swift", "opening_brace", line=5),
            ]
            budget = make_budget(
                {
                    "Sources/PetrelCatbird/Support/A.swift": {"identifier_name": 2},
                    "Sources/PetrelCatbird/Support/B.swift": {"opening_brace": 1},
                }
            )
            base = self._write_json(tmp_path, "base.json", legacy)
            head = self._write_json(tmp_path, "head.json", budget)

            proc = self._run_cli("--diff-budgets", str(base), str(head))
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            self.assertIn("unchanged", proc.stdout)

    def test_diff_budgets_growth_and_new_file_fail(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp)
            base = self._write_json(
                tmp_path,
                "base.json",
                make_budget({"Sources/PetrelCatbird/Support/Old.swift": {"opening_brace": 2}}),
            )
            head = self._write_json(
                tmp_path,
                "head.json",
                make_budget({"Sources/PetrelCatbird/Support/New.swift": {"opening_brace": 1}}),
            )

            proc = self._run_cli("--diff-budgets", str(base), str(head))
            self.assertEqual(proc.returncode, 1)
            self.assertIn("Sources/PetrelCatbird/Support/New.swift", proc.stderr)
            self.assertIn("[NEW FILE]", proc.stderr)

    def test_diff_budgets_reductions_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp)
            base = self._write_json(
                tmp_path,
                "base.json",
                make_budget({"Sources/PetrelCatbird/Support/A.swift": {"identifier_name": 2}}),
            )
            head = self._write_json(
                tmp_path,
                "head.json",
                make_budget({"Sources/PetrelCatbird/Support/A.swift": {"identifier_name": 1}}),
            )

            proc = self._run_cli("--diff-budgets", str(base), str(head))
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            self.assertIn("reduced by 1", proc.stdout)

    def test_check_reports_exact_locations_and_supports_scoped_files_and_write_budget(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp)
            repo_root = tmp_path / "repo"
            repo_root.mkdir()
            budget = self._write_json(
                tmp_path,
                "budget.json",
                make_budget({"Sources/PetrelCatbird/Support/A.swift": {"identifier_name": 1}}),
            )
            report = self._write_json(
                tmp_path,
                "live.json",
                [
                    make_report_entry(
                        str(repo_root / "Sources/PetrelCatbird/Support/A.swift"),
                        "identifier_name",
                        line=33,
                        character=9,
                        reason="Variable name 'x' is too short",
                    ),
                    make_report_entry(
                        str(repo_root / "Sources/PetrelCatbird/Support/B.swift"),
                        "force_cast",
                        line=12,
                        character=5,
                        reason="Force casts should be avoided",
                    ),
                ],
            )

            proc_scoped = self._run_cli(
                "--check",
                "--budget",
                str(budget),
                "--report",
                str(report),
                "--repo-root",
                str(repo_root),
                "--files",
                "Sources/PetrelCatbird/Support/A.swift",
            )
            self.assertEqual(proc_scoped.returncode, 0, msg=proc_scoped.stderr)

            proc_full = self._run_cli(
                "--check",
                "--budget",
                str(budget),
                "--report",
                str(report),
                "--repo-root",
                str(repo_root),
            )
            self.assertEqual(proc_full.returncode, 1)
            self.assertIn(
                "Sources/PetrelCatbird/Support/B.swift:12:5: force_cast — Force casts should be avoided",
                proc_full.stderr,
            )

            out = tmp_path / "out.json"
            proc_write = self._run_cli(
                "--write-budget",
                "--report",
                str(report),
                "--output",
                str(out),
                "--repo-root",
                str(repo_root),
            )
            self.assertEqual(proc_write.returncode, 0, msg=proc_write.stderr)
            self.assertEqual(
                json.loads(out.read_text(encoding="utf-8")),
                make_budget(
                    {
                        "Sources/PetrelCatbird/Support/A.swift": {"identifier_name": 1},
                        "Sources/PetrelCatbird/Support/B.swift": {"force_cast": 1},
                    }
                ),
            )

            malformed = tmp_path / "bad.json"
            malformed.write_text("{broken", encoding="utf-8")
            proc_bad = self._run_cli("--check", "--budget", str(budget), "--report", str(malformed))
            self.assertEqual(proc_bad.returncode, 2)
            self.assertIn("ERROR:", proc_bad.stderr)

    def test_real_repository_budget_parses_quickly(self) -> None:
        start = time.monotonic()
        counts = RATCHET.load_budget_counts(REAL_BUDGET, repo_root=REPO_ROOT)
        elapsed = time.monotonic() - start
        self.assertGreater(sum(counts.values()), 0)
        self.assertLess(elapsed, 1.0, f"Budget parse took {elapsed:.3f}s, expected < 1s")


if __name__ == "__main__":
    unittest.main()
