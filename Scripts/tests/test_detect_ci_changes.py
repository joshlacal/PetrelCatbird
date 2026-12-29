import importlib.util
import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPT_PATH = pathlib.Path(__file__).resolve().parent.parent / "detect-ci-changes.py"


def load_module():
    spec = importlib.util.spec_from_file_location("detect_ci_changes_petrel_catbird", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


MOD = load_module()


class DetectCIChangesTests(unittest.TestCase):
    def test_rust_only_pr_skips_swift_and_kotlin(self) -> None:
        result = MOD.evaluate_paths(["rust/petrel-catbird/src/lib.rs"])
        self.assertFalse(result["swift"])
        self.assertFalse(result["scripts"])
        self.assertTrue(result["rust"])
        self.assertFalse(result["kotlin"])
        self.assertTrue(result["codegen"])
        self.assertFalse(result["dependency_security"])

    def test_kotlin_only_pr_skips_swift_and_rust(self) -> None:
        result = MOD.evaluate_paths(["kotlin/src/main/kotlin/Example.kt"])
        self.assertFalse(result["swift"])
        self.assertFalse(result["rust"])
        self.assertTrue(result["kotlin"])
        self.assertTrue(result["codegen"])
        self.assertFalse(result["dependency_security"])

    def test_docs_only_pr_skips_all_heavy_jobs(self) -> None:
        result = MOD.evaluate_paths(["README.md", "CODEGEN_PROVENANCE.md"])
        self.assertFalse(any(result.values()))

    def test_scripts_only_pr_runs_scripts_without_swift_xcode(self) -> None:
        result = MOD.evaluate_paths(
            ["Scripts/detect-ci-changes.py", "Scripts/tests/test_detect_ci_changes.py"]
        )
        self.assertFalse(result["swift"])
        self.assertTrue(result["scripts"])
        self.assertFalse(result["rust"])
        self.assertFalse(result["kotlin"])
        self.assertFalse(result["codegen"])
        self.assertFalse(result["dependency_security"])

    def test_root_and_nested_lockfiles_trigger_dependency_security(self) -> None:
        root_lock = MOD.evaluate_paths(["Package.resolved"])
        self.assertTrue(root_lock["dependency_security"])
        self.assertTrue(root_lock["swift"])

        gradle_lock = MOD.evaluate_paths(["kotlin/gradle.lockfile"])
        self.assertTrue(gradle_lock["dependency_security"])
        self.assertTrue(gradle_lock["kotlin"])
        self.assertFalse(gradle_lock["swift"])

    def test_workflow_dispatch_and_tags_enable_all_groups(self) -> None:
        outputs, files = MOD.detect_changes(event_name="workflow_dispatch")
        self.assertTrue(all(outputs.values()))
        self.assertIsNone(files)

        outputs, files = MOD.detect_changes(event_name="push", ref_type="tag")
        self.assertTrue(all(outputs.values()))
        self.assertIsNone(files)

    def test_pull_request_git_diff_non_swift_change(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = pathlib.Path(tmp)

            def git(*args: str) -> str:
                res = subprocess.run(
                    ["git", *args],
                    cwd=repo,
                    check=True,
                    text=True,
                    capture_output=True,
                )
                return res.stdout.strip()

            git("init", "-b", "main")
            git("config", "user.email", "test@example.com")
            git("config", "user.name", "Test")

            (repo / "rust").mkdir()
            (repo / "rust" / "lib.rs").write_text("pub fn a() {}\n", encoding="utf-8")
            git("add", ".")
            git("commit", "-m", "initial")
            base_sha = git("rev-parse", "HEAD")

            git("checkout", "-b", "rust-change")
            (repo / "rust" / "lib.rs").write_text("pub fn b() {}\n", encoding="utf-8")
            git("add", ".")
            git("commit", "-m", "update rust")

            outputs, files = MOD.detect_changes(
                event_name="pull_request",
                event_base_sha=base_sha,
                cwd=repo,
            )
            self.assertEqual(files, ["rust/lib.rs"])
            self.assertFalse(outputs["swift"])
            self.assertTrue(outputs["rust"])
            self.assertTrue(outputs["codegen"])
            self.assertFalse(outputs["kotlin"])


if __name__ == "__main__":
    unittest.main()
