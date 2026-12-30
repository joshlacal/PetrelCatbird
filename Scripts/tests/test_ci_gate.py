import pathlib
import subprocess
import unittest

WORKFLOW_PATH = (
    pathlib.Path(__file__).resolve().parents[2]
    / ".github"
    / "workflows"
    / "ci-gate.yml"
)

CHANGE_OUTPUTS = (
    ("swift", "CHANGES_SWIFT"),
    ("scripts", "CHANGES_SCRIPTS"),
    ("rust", "CHANGES_RUST"),
    ("kotlin", "CHANGES_KOTLIN"),
    ("codegen", "CHANGES_CODEGEN"),
    ("dependency_security", "CHANGES_DEPENDENCY_SECURITY"),
)

DOWNSTREAM_JOBS = (
    ("macos", "MACOS_RESULT"),
    ("lint", "LINT_RESULT"),
    ("release-manifest", "RELEASE_MANIFEST_RESULT"),
    ("rust", "RUST_RESULT"),
    ("kotlin", "KOTLIN_RESULT"),
    ("codegen", "CODEGEN_RESULT"),
    ("osv-scan", "OSV_SCAN_RESULT"),
)


def extract_ci_gate_step(workflow_text: str) -> tuple[dict[str, str], str]:
    """Extract the env mapping and run block scalar from the ci-gate job in ci-gate.yml."""
    lines = workflow_text.splitlines()
    in_ci_gate = False
    in_env = False
    env_indent: int | None = None
    env_map: dict[str, str] = {}
    run_lines: list[str] = []
    run_indent: int | None = None

    for line in lines:
        stripped = line.lstrip(" ")
        indent = len(line) - len(stripped)

        if not in_ci_gate:
            if indent == 2 and stripped == "ci-gate:":
                in_ci_gate = True
            continue

        if stripped and indent <= 2:
            break

        if run_indent is not None:
            if not stripped:
                run_lines.append("")
                continue
            if indent > run_indent:
                run_lines.append(line[run_indent + 2 :])
                continue
            break

        if in_env:
            if not stripped:
                continue
            if env_indent is not None and indent <= env_indent:
                in_env = False
            else:
                key, _, value = stripped.partition(":")
                env_map[key.strip()] = value.strip()
                continue

        if stripped == "env:":
            in_env = True
            env_indent = indent
        elif stripped == "run: |":
            run_indent = indent

    assert env_map, "Failed to extract env block from ci-gate job in .github/workflows/ci-gate.yml"
    assert run_lines, "Failed to extract run script from ci-gate job in .github/workflows/ci-gate.yml"
    return env_map, "\n".join(run_lines) + "\n"


class CIGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        workflow_text = WORKFLOW_PATH.read_text(encoding="utf-8")
        cls.env_map, cls.gate_script = extract_ci_gate_step(workflow_text)

    def run_gate(
        self,
        *,
        changes_result: str | None = "success",
        changes_swift: str | None = "false",
        changes_scripts: str | None = "false",
        changes_rust: str | None = "false",
        changes_kotlin: str | None = "false",
        changes_codegen: str | None = "false",
        changes_dependency_security: str | None = "false",
        macos_result: str | None = "skipped",
        lint_result: str | None = "skipped",
        release_manifest_result: str | None = "skipped",
        rust_result: str | None = "skipped",
        kotlin_result: str | None = "skipped",
        codegen_result: str | None = "skipped",
        osv_scan_result: str | None = "skipped",
    ) -> subprocess.CompletedProcess[str]:
        env: dict[str, str] = {"PATH": "/usr/bin:/bin"}
        mapping = {
            "CHANGES_RESULT": changes_result,
            "CHANGES_SWIFT": changes_swift,
            "CHANGES_SCRIPTS": changes_scripts,
            "CHANGES_RUST": changes_rust,
            "CHANGES_KOTLIN": changes_kotlin,
            "CHANGES_CODEGEN": changes_codegen,
            "CHANGES_DEPENDENCY_SECURITY": changes_dependency_security,
            "MACOS_RESULT": macos_result,
            "LINT_RESULT": lint_result,
            "RELEASE_MANIFEST_RESULT": release_manifest_result,
            "RUST_RESULT": rust_result,
            "KOTLIN_RESULT": kotlin_result,
            "CODEGEN_RESULT": codegen_result,
            "OSV_SCAN_RESULT": osv_scan_result,
        }
        for key, value in mapping.items():
            if value is not None:
                env[key] = value

        return subprocess.run(
            ["bash", "-c", self.gate_script],
            env=env,
            check=False,
            text=True,
            capture_output=True,
        )

    def test_workflow_wires_all_changes_outputs_and_job_results(self) -> None:
        self.assertEqual(self.env_map.get("CHANGES_RESULT"), "${{ needs.changes.result }}")
        for output_name, env_key in CHANGE_OUTPUTS:
            self.assertEqual(
                self.env_map.get(env_key),
                f"${{{{ needs.changes.outputs.{output_name} }}}}",
            )
        for job_name, env_key in DOWNSTREAM_JOBS:
            self.assertEqual(
                self.env_map.get(env_key),
                f"${{{{ needs.{job_name}.result }}}}",
            )

    def test_docs_only_pr_passes_when_all_downstream_jobs_skipped(self) -> None:
        res = self.run_gate()
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        self.assertIn("CI Gate passed.", res.stdout)

    def test_all_requested_jobs_succeeding_passes(self) -> None:
        res = self.run_gate(
            changes_swift="true",
            changes_scripts="true",
            changes_rust="true",
            changes_kotlin="true",
            changes_codegen="true",
            changes_dependency_security="true",
            macos_result="success",
            lint_result="success",
            release_manifest_result="success",
            rust_result="success",
            kotlin_result="success",
            codegen_result="success",
            osv_scan_result="success",
        )
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        self.assertIn("CI Gate passed.", res.stdout)

    def test_rejects_skipped_job_when_detection_requested_that_job(self) -> None:
        scenarios = [
            (
                "macos",
                {"changes_swift": "true", "macos_result": "skipped", "lint_result": "success", "release_manifest_result": "success"},
            ),
            (
                "lint",
                {"changes_swift": "true", "macos_result": "success", "lint_result": "skipped", "release_manifest_result": "success"},
            ),
            (
                "release-manifest",
                {"changes_swift": "true", "macos_result": "success", "lint_result": "success", "release_manifest_result": "skipped"},
            ),
            (
                "release-manifest",
                {"changes_scripts": "true", "release_manifest_result": "skipped"},
            ),
            (
                "rust",
                {"changes_rust": "true", "rust_result": "skipped"},
            ),
            (
                "kotlin",
                {"changes_kotlin": "true", "kotlin_result": "skipped"},
            ),
            (
                "codegen",
                {"changes_codegen": "true", "codegen_result": "skipped"},
            ),
            (
                "osv-scan",
                {"changes_dependency_security": "true", "osv_scan_result": "skipped"},
            ),
        ]
        for job_name, kwargs in scenarios:
            with self.subTest(job=job_name, kwargs=kwargs):
                res = self.run_gate(**kwargs)
                self.assertNotEqual(res.returncode, 0)
                self.assertIn(
                    f"Job '{job_name}' was requested by change detection and must succeed (result=skipped).",
                    res.stderr,
                )

    def test_rejects_failed_or_cancelled_job_when_requested_or_not(self) -> None:
        for requested in ("true", "false"):
            for bad_status in ("failure", "cancelled", ""):
                with self.subTest(requested=requested, status=bad_status):
                    res = self.run_gate(
                        changes_rust=requested,
                        rust_result=bad_status,
                    )
                    self.assertNotEqual(res.returncode, 0)
                    self.assertIn("Job 'rust'", res.stderr)

    def test_scripts_only_pr_passes_with_only_release_manifest_succeeding(self) -> None:
        res = self.run_gate(
            changes_scripts="true",
            release_manifest_result="success",
        )
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        self.assertIn("CI Gate passed.", res.stdout)

    def test_fails_when_changes_job_did_not_succeed(self) -> None:
        for bad_changes in ("failure", "cancelled", "skipped", ""):
            with self.subTest(changes_result=bad_changes):
                res = self.run_gate(changes_result=bad_changes)
                self.assertNotEqual(res.returncode, 0)
                self.assertIn("Job 'changes' did not succeed", res.stderr)

    def test_fails_when_any_changes_output_is_absent_or_invalid(self) -> None:
        kwarg_map = {
            "swift": "changes_swift",
            "scripts": "changes_scripts",
            "rust": "changes_rust",
            "kotlin": "changes_kotlin",
            "codegen": "changes_codegen",
            "dependency_security": "changes_dependency_security",
        }
        for output_name, kwarg_name in kwarg_map.items():
            for absent in (None, ""):
                with self.subTest(output=output_name, value=absent):
                    res = self.run_gate(**{kwarg_name: absent})
                    self.assertNotEqual(res.returncode, 0)
                    self.assertIn(
                        f"Job 'changes' did not emit required output '{output_name}'.",
                        res.stderr,
                    )
            for invalid in ("yes", "1", "TRUE", "False"):
                with self.subTest(output=output_name, value=invalid):
                    res = self.run_gate(**{kwarg_name: invalid})
                    self.assertNotEqual(res.returncode, 0)
                    self.assertIn(
                        f"Job 'changes' emitted invalid output '{output_name}={invalid}'",
                        res.stderr,
                    )


if __name__ == "__main__":
    unittest.main()
