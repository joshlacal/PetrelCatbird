"""Unit tests for Scripts/install-swiftformat.sh, run-swiftlint.sh, and run-swiftformat.sh."""

from __future__ import annotations

import json
import os
import pathlib
import platform
import stat
import subprocess
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "Scripts"


def _platform_suffix() -> str:
    os_name = platform.system()
    arch_name = platform.machine()
    if os_name == "Darwin":
        return "macos"
    if os_name == "Linux" and arch_name in ("x86_64", "amd64"):
        return "linux-amd64"
    if os_name == "Linux" and arch_name in ("aarch64", "arm64"):
        return "linux-arm64"
    raise unittest.SkipTest(f"Unsupported test platform: {os_name}/{arch_name}")


def _write_executable(path: pathlib.Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


class PetrelCatbirdRunnerScriptsTests(unittest.TestCase):
    def _make_stub_tools(
        self,
        tools_root: pathlib.Path,
        args_log: pathlib.Path,
        *,
        swiftlint_report: list[dict[str, object]] | None = None,
        swiftlint_exit_code: int = 0,
    ) -> None:
        platform_suffix = _platform_suffix()
        report_json = json.dumps(swiftlint_report if swiftlint_report is not None else [])
        _write_executable(
            tools_root / f"swiftlint-0.65.1-{platform_suffix}" / "swiftlint",
            f"""#!/usr/bin/env bash
if [[ "${{1:-}}" == "version" ]]; then
  echo "0.65.1"
  exit 0
fi
printf 'SWIFTLINT:%s\\n' "$*" > "{args_log}"
printf '%s\\n' '{report_json}'
exit {swiftlint_exit_code}
""",
        )
        _write_executable(
            tools_root / f"swiftformat-0.64.0-{platform_suffix}" / "swiftformat",
            f"""#!/usr/bin/env bash
if [[ "${{1:-}}" == "--version" ]]; then
  echo "0.64.0"
  exit 0
fi
printf 'SWIFTFORMAT:%s\\n' "$*" > "{args_log}"
""",
        )

    def _make_poisoned_path(self, fake_bin_dir: pathlib.Path) -> str:
        for tool in ("swiftlint", "swiftformat"):
            _write_executable(
                fake_bin_dir / tool,
                f"#!/usr/bin/env bash\necho 'ERROR: unpinned PATH {tool} invoked' >&2\nexit 99\n",
            )
        return f"{fake_bin_dir}:{os.environ.get('PATH', '')}"

    def test_run_swiftlint_uses_cached_pinned_binary_and_ignores_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp)
            tools_root = tmp_path / "tools"
            args_log = tmp_path / "args.log"
            self._make_stub_tools(tools_root, args_log, swiftlint_report=[], swiftlint_exit_code=2)

            env = os.environ.copy()
            env["SWIFTLINT_TOOLS_ROOT"] = str(tools_root)
            env["PATH"] = self._make_poisoned_path(tmp_path / "bad-path")

            proc = subprocess.run(
                [str(SCRIPTS_DIR / "run-swiftlint.sh")],
                cwd=REPO_ROOT,
                env=env,
                text=True,
                capture_output=True,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            self.assertEqual(
                args_log.read_text(encoding="utf-8").strip(),
                "SWIFTLINT:lint --reporter json --quiet",
            )

            proc = subprocess.run(
                [str(SCRIPTS_DIR / "run-swiftlint.sh"), "Sources/PetrelCatbird/Support/SpaceBlobLocator.swift"],
                cwd=REPO_ROOT,
                env=env,
                text=True,
                capture_output=True,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            self.assertEqual(
                args_log.read_text(encoding="utf-8").strip(),
                "SWIFTLINT:lint --reporter json --quiet --force-exclude -- Sources/PetrelCatbird/Support/SpaceBlobLocator.swift",
            )

    def test_run_swiftlint_fails_on_budget_regression(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp)
            tools_root = tmp_path / "tools"
            args_log = tmp_path / "args.log"
            self._make_stub_tools(
                tools_root,
                args_log,
                swiftlint_report=[
                    {
                        "file": str(REPO_ROOT / "Sources/PetrelCatbird/NewUnbudgetedFile.swift"),
                        "line": 12,
                        "character": 5,
                        "rule_id": "force_unwrapping",
                        "reason": "Force unwrapping should be avoided",
                        "severity": "Warning",
                    }
                ],
                swiftlint_exit_code=2,
            )

            env = os.environ.copy()
            env["SWIFTLINT_TOOLS_ROOT"] = str(tools_root)
            env["PATH"] = self._make_poisoned_path(tmp_path / "bad-path")

            proc = subprocess.run(
                [str(SCRIPTS_DIR / "run-swiftlint.sh"), "Sources/PetrelCatbird/NewUnbudgetedFile.swift"],
                cwd=REPO_ROOT,
                env=env,
                text=True,
                capture_output=True,
            )
            self.assertEqual(proc.returncode, 1, msg=proc.stdout + proc.stderr)
            self.assertIn("NewUnbudgetedFile.swift", proc.stderr)

    def test_run_swiftlint_propagates_unexpected_exit_code(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp)
            tools_root = tmp_path / "tools"
            args_log = tmp_path / "args.log"
            self._make_stub_tools(tools_root, args_log, swiftlint_report=[], swiftlint_exit_code=3)

            env = os.environ.copy()
            env["SWIFTLINT_TOOLS_ROOT"] = str(tools_root)
            env["PATH"] = self._make_poisoned_path(tmp_path / "bad-path")

            proc = subprocess.run(
                [str(SCRIPTS_DIR / "run-swiftlint.sh")],
                cwd=REPO_ROOT,
                env=env,
                text=True,
                capture_output=True,
            )
            self.assertEqual(proc.returncode, 3, msg=proc.stdout + proc.stderr)

    def test_run_swiftformat_always_excludes_generated_and_ignores_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp)
            tools_root = tmp_path / "tools"
            args_log = tmp_path / "args.log"
            self._make_stub_tools(tools_root, args_log)

            env = os.environ.copy()
            env["SWIFTFORMAT_TOOLS_ROOT"] = str(tools_root)
            env["PATH"] = self._make_poisoned_path(tmp_path / "bad-path")

            proc = subprocess.run(
                [str(SCRIPTS_DIR / "run-swiftformat.sh")],
                cwd=REPO_ROOT,
                env=env,
                text=True,
                capture_output=True,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            self.assertEqual(
                args_log.read_text(encoding="utf-8").strip(),
                "SWIFTFORMAT:Sources Tests --exclude Sources/PetrelCatbird/Generated --lint",
            )

            proc = subprocess.run(
                [str(SCRIPTS_DIR / "run-swiftformat.sh"), "Sources/PetrelCatbird/Support/SpaceBlobLocator.swift"],
                cwd=REPO_ROOT,
                env=env,
                text=True,
                capture_output=True,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            self.assertEqual(
                args_log.read_text(encoding="utf-8").strip(),
                "SWIFTFORMAT:--exclude Sources/PetrelCatbird/Generated --lint Sources/PetrelCatbird/Support/SpaceBlobLocator.swift",
            )


class PetrelCatbirdBudgetRatchetTests(unittest.TestCase):
    SCRIPT = SCRIPTS_DIR / "check-swiftlint-budget-ratchet.sh"

    def _init_git_repo(self, root: pathlib.Path) -> None:
        for cmd in (
            ["git", "init"],
            ["git", "config", "user.email", "test@example.com"],
            ["git", "config", "user.name", "Test User"],
        ):
            subprocess.run(cmd, cwd=root, check=True, capture_output=True)

    def test_staged_growth_fails_and_shrink_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = pathlib.Path(tmpdir)
            self._init_git_repo(root)
            budget = root / ".swiftlint-budget.json"
            base_budget = {
                "files": {"Sources/PetrelCatbird/A.swift": {"identifier_name": 1}},
                "schemaVersion": 1,
            }
            budget.write_text(json.dumps(base_budget, indent=2) + "\n", encoding="utf-8")
            subprocess.run(["git", "add", ".swiftlint-budget.json"], cwd=root, check=True)
            subprocess.run(["git", "commit", "-m", "base"], cwd=root, check=True, capture_output=True)

            grown = {
                "files": {"Sources/PetrelCatbird/A.swift": {"identifier_name": 2}},
                "schemaVersion": 1,
            }
            budget.write_text(json.dumps(grown, indent=2) + "\n", encoding="utf-8")
            subprocess.run(["git", "add", ".swiftlint-budget.json"], cwd=root, check=True)

            proc_grow = subprocess.run(
                [str(self.SCRIPT), "--staged"],
                cwd=root,
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc_grow.returncode, 1, msg=proc_grow.stdout + proc_grow.stderr)
            self.assertIn("Sources/PetrelCatbird/A.swift", proc_grow.stderr)

            shrunk = {"files": {}, "schemaVersion": 1}
            budget.write_text(json.dumps(shrunk, indent=2) + "\n", encoding="utf-8")
            subprocess.run(["git", "add", ".swiftlint-budget.json"], cwd=root, check=True)

            proc_shrink = subprocess.run(
                [str(self.SCRIPT), "--staged"],
                cwd=root,
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc_shrink.returncode, 0, msg=proc_shrink.stderr)

    def test_base_ref_mode_and_empty_self_check(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = pathlib.Path(tmpdir)
            self._init_git_repo(root)
            budget = root / ".swiftlint-budget.json"
            base_budget = {
                "files": {"Sources/PetrelCatbird/A.swift": {"identifier_name": 1}},
                "schemaVersion": 1,
            }
            budget.write_text(json.dumps(base_budget, indent=2) + "\n", encoding="utf-8")
            subprocess.run(["git", "add", ".swiftlint-budget.json"], cwd=root, check=True)
            subprocess.run(["git", "commit", "-m", "base"], cwd=root, check=True, capture_output=True)
            base_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()

            grown = {
                "files": {
                    "Sources/PetrelCatbird/A.swift": {"identifier_name": 1},
                    "Sources/PetrelCatbird/New.swift": {"force_unwrapping": 1},
                },
                "schemaVersion": 1,
            }
            budget.write_text(json.dumps(grown, indent=2) + "\n", encoding="utf-8")

            proc_fail = subprocess.run(
                [str(self.SCRIPT), "--base-ref", base_sha],
                cwd=root,
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc_fail.returncode, 1)
            self.assertIn("Sources/PetrelCatbird/New.swift", proc_fail.stderr)

            proc_self = subprocess.run(
                [str(self.SCRIPT), "--base-ref", ""],
                cwd=root,
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc_self.returncode, 0, msg=proc_self.stderr)


if __name__ == "__main__":
    unittest.main()
