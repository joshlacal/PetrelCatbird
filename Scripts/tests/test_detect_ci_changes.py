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
        result = MOD.evaluate_paths(
            [
                "README.md",
                "CODEGEN_PROVENANCE.md",
                "Scripts/build-docs-site.sh",
                ".github/workflows/docs-pages.yml",
            ]
        )
        self.assertFalse(any(result.values()))

    def test_swiftlint_budget_ratchet_script_enables_swift_group(self) -> None:
        result = MOD.evaluate_paths(["Scripts/check-swiftlint-budget-ratchet.sh"])
        self.assertTrue(result["swift"])
        self.assertFalse(result["scripts"])
        self.assertFalse(result["rust"])
        self.assertFalse(result["kotlin"])
        self.assertFalse(result["codegen"])
        self.assertFalse(result["dependency_security"])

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

    def test_rust_lockfile_only_pr_triggers_dependency_security(self) -> None:
        for path in (
            "rust/petrel-catbird/Cargo.lock",
            "rust/parity/Cargo.lock",
            "Cargo.lock",
        ):
            with self.subTest(path=path):
                result = MOD.evaluate_paths([path])
                self.assertTrue(result["dependency_security"])
                self.assertFalse(result["swift"])
                self.assertFalse(result["scripts"])
                self.assertFalse(result["kotlin"])
                if path.startswith("rust/"):
                    self.assertTrue(result["rust"])
                    self.assertTrue(result["codegen"])
                else:
                    self.assertFalse(result["rust"])
                    self.assertFalse(result["codegen"])

    def test_osv_scanner_config_triggers_dependency_security_only(self) -> None:
        result = MOD.evaluate_paths(["osv-scanner.toml"])
        self.assertTrue(result["dependency_security"])
        self.assertFalse(result["swift"])
        self.assertFalse(result["scripts"])
        self.assertFalse(result["rust"])
        self.assertFalse(result["kotlin"])
        self.assertFalse(result["codegen"])

    def test_ci_gate_workflow_enables_all_affected_job_groups(self) -> None:
        for path in (
            ".github/workflows/ci-gate.yml",
            "./.github/workflows/ci-gate.yml",
            "././.github/workflows/ci-gate.yml",
            r".\.github\workflows\ci-gate.yml",
        ):
            with self.subTest(path=path):
                result = MOD.evaluate_paths([path])
                self.assertTrue(result["swift"])
                self.assertFalse(result["scripts"])
                self.assertTrue(result["rust"])
                self.assertTrue(result["kotlin"])
                self.assertTrue(result["codegen"])
                self.assertTrue(result["dependency_security"])

    def test_resolve_petrel_pin_action_enables_language_and_codegen_groups(self) -> None:
        for path in (
            ".github/actions/resolve-petrel-pin/action.yml",
            "./.github/actions/resolve-petrel-pin/action.yml",
        ):
            with self.subTest(path=path):
                result = MOD.evaluate_paths([path])
                self.assertTrue(result["swift"])
                self.assertFalse(result["scripts"])
                self.assertTrue(result["rust"])
                self.assertTrue(result["kotlin"])
                self.assertTrue(result["codegen"])
                self.assertFalse(result["dependency_security"])

    def test_swift_dotfile_configs_enable_swift_group(self) -> None:
        for path in (
            ".swiftformat",
            "./.swiftformat",
            ".swiftlint-budget.json",
            "./.swiftlint-budget.json",
            ".swiftlint.yml",
        ):
            with self.subTest(path=path):
                result = MOD.evaluate_paths([path])
                self.assertTrue(result["swift"])
                self.assertFalse(result["scripts"])
                self.assertFalse(result["rust"])
                self.assertFalse(result["kotlin"])
                self.assertFalse(result["codegen"])
                self.assertFalse(result["dependency_security"])

    def test_dotfile_ruleset_and_dependency_security_workflow(self) -> None:
        ruleset = MOD.evaluate_paths([".github/rulesets/main.json"])
        self.assertTrue(ruleset["scripts"])
        self.assertFalse(ruleset["swift"])
        self.assertFalse(ruleset["rust"])
        self.assertFalse(ruleset["kotlin"])
        self.assertFalse(ruleset["codegen"])
        self.assertFalse(ruleset["dependency_security"])

        dep_sec = MOD.evaluate_paths([".github/workflows/dependency-security.yml"])
        self.assertTrue(dep_sec["dependency_security"])
        self.assertFalse(dep_sec["swift"])
        self.assertFalse(dep_sec["scripts"])
        self.assertFalse(dep_sec["rust"])
        self.assertFalse(dep_sec["kotlin"])
        self.assertFalse(dep_sec["codegen"])

    def test_normalize_path_strips_only_explicit_dot_slash_prefix(self) -> None:
        self.assertEqual(
            MOD.normalize_path(".github/workflows/ci-gate.yml"),
            ".github/workflows/ci-gate.yml",
        )
        self.assertEqual(
            MOD.normalize_path("./.github/workflows/ci-gate.yml"),
            ".github/workflows/ci-gate.yml",
        )
        self.assertEqual(
            MOD.normalize_path("././.swiftformat"),
            ".swiftformat",
        )
        self.assertEqual(
            MOD.normalize_path("..swiftlint.yml"),
            "..swiftlint.yml",
        )
        self.assertEqual(
            MOD.normalize_path("/.github/workflows/ci-gate.yml"),
            "/.github/workflows/ci-gate.yml",
        )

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
