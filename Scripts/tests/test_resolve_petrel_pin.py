import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path


def _load_module():
    script_path = Path(__file__).resolve().parents[1] / "resolve-petrel-pin.py"
    spec = importlib.util.spec_from_file_location("resolve_petrel_pin", script_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


resolve_petrel_pin_mod = _load_module()


class ResolvePetrelPinTests(unittest.TestCase):
    def _write_repo(self, root: Path, manifest: str, pins: list[dict]) -> None:
        (root / "Package.swift").write_text(manifest, encoding="utf-8")
        (root / "Package.resolved").write_text(
            json.dumps({"pins": pins, "version": 3}), encoding="utf-8"
        )

    def test_current_repository_pin_is_valid(self) -> None:
        repo_root = Path(__file__).resolve().parents[2]
        result = resolve_petrel_pin_mod.resolve_petrel_pin(repo_root)
        self.assertRegex(result["revision"], r"^[0-9a-f]{40}$")
        self.assertRegex(result["version"], r"^\d+\.\d+\.\d+$")

    def test_up_to_next_minor_alignment(self) -> None:
        manifest = '''
        petrelDependency = .package(
            url: "https://github.com/joshlacal/Petrel.git",
            .upToNextMinor(from: "3.2.0")
        )
        '''
        pins = [
            {
                "identity": "petrel",
                "location": "https://github.com/joshlacal/Petrel.git",
                "state": {
                    "revision": "0" * 40,
                    "version": "3.2.4",
                },
            }
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_repo(root, manifest, pins)
            result = resolve_petrel_pin_mod.resolve_petrel_pin(root)
            self.assertEqual(result, {"revision": "0" * 40, "version": "3.2.4"})

    def test_rejects_out_of_range_minor_version(self) -> None:
        manifest = '''
        petrelDependency = .package(
            url: "https://github.com/joshlacal/Petrel.git",
            .upToNextMinor(from: "3.2.0")
        )
        '''
        pins = [
            {
                "identity": "petrel",
                "location": "https://github.com/joshlacal/Petrel.git",
                "state": {
                    "revision": "a" * 40,
                    "version": "3.3.0",
                },
            }
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_repo(root, manifest, pins)
            with self.assertRaisesRegex(ValueError, "does not satisfy"):
                resolve_petrel_pin_mod.resolve_petrel_pin(root)

    def test_rejects_unconditional_path_dependency(self) -> None:
        manifest = '''
        let dep = .package(path: "../Petrel")
        petrelDependency = .package(
            url: "https://github.com/joshlacal/Petrel.git",
            .upToNextMinor(from: "3.2.0")
        )
        '''
        pins = [
            {
                "identity": "petrel",
                "location": "https://github.com/joshlacal/Petrel.git",
                "state": {
                    "revision": "b" * 40,
                    "version": "3.2.0",
                },
            }
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_repo(root, manifest, pins)
            with self.assertRaisesRegex(ValueError, "Unconditional path"):
                resolve_petrel_pin_mod.resolve_petrel_pin(root)

    def test_rejects_revision_pin_in_manifest(self) -> None:
        manifest = '''
        petrelDependency = .package(
            url: "https://github.com/joshlacal/Petrel.git",
            revision: "0917105ec47cc4cea96dd53bc6425eb767fd9434"
        )
        '''
        pins = [
            {
                "identity": "petrel",
                "location": "https://github.com/joshlacal/Petrel.git",
                "state": {
                    "revision": "0917105ec47cc4cea96dd53bc6425eb767fd9434",
                    "version": "3.2.0",
                },
            }
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_repo(root, manifest, pins)
            with self.assertRaisesRegex(ValueError, "revision or branch"):
                resolve_petrel_pin_mod.resolve_petrel_pin(root)

    def test_github_output_file_written(self) -> None:
        repo_root = Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory() as tmp:
            out_file = Path(tmp) / "github_output.txt"
            rc = resolve_petrel_pin_mod.main(
                ["--repo", str(repo_root), "--github-output", str(out_file)]
            )
            self.assertEqual(rc, 0)
            lines = out_file.read_text(encoding="utf-8").splitlines()
            self.assertTrue(any(line.startswith("revision=") for line in lines))
            self.assertTrue(any(line.startswith("version=") for line in lines))


if __name__ == "__main__":
    unittest.main()
