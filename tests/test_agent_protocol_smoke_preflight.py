from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import agent_protocol_smoke_preflight as preflight


class SmokePreflightTests(unittest.TestCase):
    def make_trial(self, root: Path) -> None:
        candidates = root / "candidates"
        candidates.mkdir(parents=True)
        entries = {}
        for name in ("v4", "v4-lite", "v4.1"):
            path = candidates / f"{name}.md"
            path.write_text(f"# Frozen candidate {name}\n", encoding="utf-8")
            entries[name] = {
                "source_ref": f"https://example.invalid/source/{name}",
                "license": "owner-provided test fixture",
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            }
        (candidates / "manifest.json").write_text(
            json.dumps({"candidates": entries}), encoding="utf-8"
        )

        for task in preflight.TASKS:
            task_root = root / "tasks" / task
            workspace = task_root / "workspace"
            evaluator = root / "evaluators" / task
            workspace.mkdir(parents=True)
            evaluator.mkdir(parents=True)
            (task_root / "prompt.md").write_text(f"Task: {task}\n", encoding="utf-8")
            (task_root / "init.sh").write_text("#!/bin/sh\nset -eu\n", encoding="utf-8")
            (workspace / "README.txt").write_text("visible baseline\n", encoding="utf-8")
            (task_root / "PASS_TO_PASS.txt").write_text("baseline-001\n", encoding="utf-8")
            (task_root / "FAIL_TO_PASS.txt").write_text("acceptance-001\n", encoding="utf-8")
            (evaluator / "evaluate.sh").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")

    def run_preflight(self, root: Path, seed: int = 7173) -> tuple[int, str]:
        output = io.StringIO()
        with patch.object(sys, "argv", ["agent_protocol_smoke_preflight.py", "--root", str(root), "--seed", str(seed)]):
            with contextlib.redirect_stdout(output):
                code = preflight.main()
        return code, output.getvalue()

    def test_hashes_are_stable_and_tree_records_relative_paths(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "b.txt").write_text("B", encoding="utf-8")
            (root / "a.txt").write_text("A", encoding="utf-8")
            digest, entries = preflight.tree_hash(root)
            self.assertEqual([entry["path"] for entry in entries], ["a.txt", "b.txt"])
            self.assertEqual(digest, preflight.tree_hash(root)[0])

    def test_valid_fixture_produces_blinded_24_run_plan_but_no_isolation_claim(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.make_trial(root)
            code, output = self.run_preflight(root)
            result = json.loads(output)
            self.assertEqual(code, 0)
            self.assertEqual(result["status"], "PREFLIGHT_OK_ISOLATION_NOT_PROVEN")
            self.assertEqual(result["runs"], 24)
            plan = json.loads((root / "trial-plan.json").read_text(encoding="utf-8"))
            self.assertEqual(len(plan), 24)
            self.assertEqual({row["blind_condition"] for row in plan}, {"A", "B", "C", "D"})
            self.assertEqual({row["task"] for row in plan}, {"small", "integration"})
            self.assertEqual({row["repetition"] for row in plan}, {1, 2, 3})
            mode = stat.S_IMODE((root / "blind-key.json").stat().st_mode)
            self.assertEqual(mode, 0o600)
            lock = json.loads((root / "fixture-lock.json").read_text(encoding="utf-8"))
            self.assertEqual(lock["matrix_runs"], 24)
            self.assertEqual(set(lock["candidate_sources"]), {"v4", "v4-lite", "v4.1"})

    def test_missing_candidate_provenance_blocks_preflight(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.make_trial(root)
            manifest_path = root / "candidates" / "manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            del manifest["candidates"]["v4.1"]
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            code, output = self.run_preflight(root)
            self.assertEqual(code, 2)
            self.assertEqual(json.loads(output)["status"], "BLOCKED")

    def test_overlapping_test_classes_block_preflight(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.make_trial(root)
            path = root / "tasks" / "small" / "FAIL_TO_PASS.txt"
            path.write_text("baseline-001\n", encoding="utf-8")
            code, output = self.run_preflight(root)
            self.assertEqual(code, 2)
            self.assertIn("appear in both classes", output)

    def test_candidate_byte_mismatch_blocks_preflight(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.make_trial(root)
            (root / "candidates" / "v4.md").write_text("# mutated\n", encoding="utf-8")
            code, output = self.run_preflight(root)
            self.assertEqual(code, 2)
            self.assertIn("SHA-256 does not match manifest", output)

    def test_post_run_verifier_detects_fixture_mutation(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.make_trial(root)
            code, _ = self.run_preflight(root)
            self.assertEqual(code, 0)
            output = io.StringIO()
            with patch.object(sys, "argv", ["agent_protocol_smoke_preflight.py", "--root", str(root), "--verify-lock"]):
                with contextlib.redirect_stdout(output):
                    self.assertEqual(preflight.main(), 0)
            self.assertIn("FIXTURE_INTEGRITY_OK", output.getvalue())
            (root / "tasks" / "small" / "workspace" / "README.txt").write_text("tampered\\n", encoding="utf-8")
            output = io.StringIO()
            with patch.object(sys, "argv", ["agent_protocol_smoke_preflight.py", "--root", str(root), "--verify-lock"]):
                with contextlib.redirect_stdout(output):
                    self.assertEqual(preflight.main(), 3)
            self.assertIn("visible workspace changed", output.getvalue())


if __name__ == "__main__":
    unittest.main()
