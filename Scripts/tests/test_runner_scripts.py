"""Unit tests for Scripts/install-swiftformat.sh, run-swiftlint.sh, and run-swiftformat.sh."""

from __future__ import annotations

import os
import pathlib
import stat
import subprocess
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "Scripts"


def _write_executable(path: pathlib.Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


class PetrelCatbirdRunnerScriptsTests(unittest.TestCase):
    def _make_stub_tools(self, tools_root: pathlib.Path, args_log: pathlib.Path) -> None:
        _write_executable(
            tools_root / "swiftlint-0.65.1" / "swiftlint",
            f"""#!/usr/bin/env bash
if [[ "${{1:-}}" == "version" ]]; then
  echo "0.65.1"
  exit 0
fi
printf 'SWIFTLINT:%s\\n' "$*" > "{args_log}"
""",
        )
        _write_executable(
            tools_root / "swiftformat-0.64.0" / "swiftformat",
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
            self._make_stub_tools(tools_root, args_log)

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
                "SWIFTLINT:lint --quiet --strict --baseline .swiftlint-baseline.json",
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
                "SWIFTLINT:lint --quiet --strict --force-exclude --baseline .swiftlint-baseline.json -- Sources/PetrelCatbird/Support/SpaceBlobLocator.swift",
            )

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


if __name__ == "__main__":
    unittest.main()
