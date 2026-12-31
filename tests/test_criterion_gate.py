#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Тесты КРИТЕРИЙ-ГЕЙТА (Ст. 1/5/6 CRITERION_LAW.md) — офлайн, без сети.

Запуск: python3 -m unittest discover -s tests -p "test_criterion_gate.py" -v
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import criterion_gate as cg  # noqa: E402


MANIFEST = {
    "repo": "rtynbirf/example",
    "pr": 1,
    "base_branch": "main",
    "tier": "machine_reproducible",
    "action": "test",
    "max_files": 2,
    "allowed_paths": ["docs/*.md", "tools/x.py"],
    "forbidden_paths": [],
}


class FakeApi:
    """DI-подмена: точные ответы API по пути (без query-строки)."""

    def __init__(self, responses: dict):
        self.responses = responses
        self.calls = []

    def get(self, path):
        self.calls.append(path)
        key = path.split("?")[0]
        if key in self.responses:
            value = self.responses[key]
            if isinstance(value, Exception):
                raise value
            return value
        raise cg.ApiError(f"нет заготовки для {path}")


def pr_payload(**over):
    base = {"state": "open", "mergeable": True, "mergeable_state": "clean",
            "changed_files": 1, "html_url": "https://github.com/x/pull/1",
            "base": {"ref": "main"}, "head": {"sha": "a" * 40}}
    base.update(over)
    return base


def green_state():
    return {
        "/repos/rtynbirf/example/pulls/1": pr_payload(),
        "/repos/rtynbirf/example/commits/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa/check-runs":
            {"total_count": 2, "check_runs": [
                {"name": "ci", "status": "completed", "conclusion": "success",
                 "html_url": "https://github.com/x/checks/1"},
                {"name": "lint", "status": "completed", "conclusion": "success",
                 "html_url": "https://github.com/x/checks/2"}]},
        "/repos/rtynbirf/example/compare/main...aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa":
            {"ahead_by": 3, "behind_by": 0, "html_url": "https://github.com/x/compare"},
        "/repos/rtynbirf/example/pulls/1/files": [
            {"filename": "docs/readme.md"}, {"filename": "tools/x.py"}],
    }


class VerdictTests(unittest.TestCase):
    def test_all_green_pass(self):
        e = cg.evaluate(MANIFEST, FakeApi(green_state()))
        self.assertEqual(e["verdict"], "PASS")
        self.assertTrue(all(c["pass"] for c in e["checks"]))
        self.assertEqual(e["head_sha"], "a" * 40)
        for key in ("ts", "repo", "pr", "head_sha", "verdict", "checks", "merged", "note"):
            self.assertIn(key, e)  # формат Ст. 5

    def test_red_check_fails(self):
        st = green_state()
        st["/repos/rtynbirf/example/commits/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa/check-runs"] = {
            "total_count": 1, "check_runs": [
                {"name": "ci", "status": "completed", "conclusion": "failure",
                 "html_url": "u"}]}
        e = cg.evaluate(MANIFEST, FakeApi(st))
        self.assertEqual(e["verdict"], "FAIL")
        self.assertIn("head_checks_green", [c["name"] for c in e["checks"] if not c["pass"]])

    def test_pending_check_is_unknown_not_fail(self):
        st = green_state()
        st["/repos/rtynbirf/example/commits/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa/check-runs"] = {
            "total_count": 1, "check_runs": [
                {"name": "ci", "status": "in_progress", "conclusion": None, "html_url": "u"}]}
        e = cg.evaluate(MANIFEST, FakeApi(st))
        self.assertEqual(e["verdict"], "UNKNOWN")  # UNKNOWN ≠ FALSE

    def test_action_required_is_red_not_unknown(self):
        st = green_state()
        st["/repos/rtynbirf/example/commits/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa/check-runs"] = {
            "total_count": 1, "check_runs": [
                {"name": "ci", "status": "completed", "conclusion": "action_required",
                 "html_url": "u"}]}
        e = cg.evaluate(MANIFEST, FakeApi(st))
        self.assertEqual(e["verdict"], "FAIL")

    def test_behind_base_fails(self):
        st = green_state()
        st["/repos/rtynbirf/example/compare/main...aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"] = {
            "ahead_by": 3, "behind_by": 16, "html_url": "u"}
        e = cg.evaluate(MANIFEST, FakeApi(st))
        self.assertEqual(e["verdict"], "FAIL")  # урок PR #89

    def test_out_of_bounds_file_fails(self):
        st = green_state()
        st["/repos/rtynbirf/example/pulls/1/files"] = [
            {"filename": "docs/a.md"}, {"filename": "secret.py"}]
        e = cg.evaluate(MANIFEST, FakeApi(st))
        self.assertEqual(e["verdict"], "FAIL")
        self.assertIn("secret.py", e["note"])

    def test_too_many_files_fails(self):
        st = green_state()
        st["/repos/rtynbirf/example/pulls/1/files"] = [
            {"filename": "docs/a.md"}, {"filename": "docs/b.md"}, {"filename": "docs/c.md"}]
        e = cg.evaluate(MANIFEST, FakeApi(st))
        self.assertEqual(e["verdict"], "FAIL")

    def test_not_mergeable_fails(self):
        st = green_state()
        st["/repos/rtynbirf/example/pulls/1"] = pr_payload(mergeable=False,
                                                            mergeable_state="dirty")
        e = cg.evaluate(MANIFEST, FakeApi(st))
        self.assertEqual(e["verdict"], "FAIL")

    def test_mergeable_null_is_unknown(self):
        st = green_state()
        st["/repos/rtynbirf/example/pulls/1"] = pr_payload(mergeable=None,
                                                            mergeable_state="unknown")
        e = cg.evaluate(MANIFEST, FakeApi(st))
        self.assertEqual(e["verdict"], "UNKNOWN")

    def test_wrong_base_branch_fails(self):
        st = green_state()
        st["/repos/rtynbirf/example/pulls/1"] = pr_payload(
            base={"ref": "dev"})
        e = cg.evaluate(MANIFEST, FakeApi(st))
        self.assertEqual(e["verdict"], "FAIL")

    def test_pinned_head_mismatch_fails(self):
        m = dict(MANIFEST, expected_head_sha="b" * 40)
        e = cg.evaluate(m, FakeApi(green_state()))
        self.assertEqual(e["verdict"], "FAIL")

    def test_no_checks_at_all_is_unknown(self):
        st = green_state()
        st["/repos/rtynbirf/example/commits/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa/check-runs"] = {
            "total_count": 0, "check_runs": []}
        st["/repos/rtynbirf/example/actions/runs"] = {"workflow_runs": []}
        e = cg.evaluate(MANIFEST, FakeApi(st))
        self.assertEqual(e["verdict"], "UNKNOWN")

    def test_workflow_runs_fallback(self):
        st = green_state()
        st["/repos/rtynbirf/example/commits/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa/check-runs"] = {
            "total_count": 0, "check_runs": []}
        st["/repos/rtynbirf/example/actions/runs"] = {"workflow_runs": [
            {"name": "ci", "status": "completed", "conclusion": "success",
             "html_url": "u"}]}
        e = cg.evaluate(MANIFEST, FakeApi(st))
        self.assertEqual(e["verdict"], "PASS")


class TierTests(unittest.TestCase):
    def test_independent_live_is_blocked_with_honest_note(self):
        m = dict(MANIFEST, tier="independent_live")
        e = cg.evaluate(m, FakeApi({}))  # API даже не опрашивается
        self.assertEqual(e["verdict"], "BLOCKED")
        self.assertEqual(e["head_sha"], None)
        self.assertIn("independent_live", e["note"])

    def _manifest_file(self, data):
        import json, tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False,
                                         encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
            return f.name

    def test_invalid_tier_rejected(self):
        with self.assertRaises(ValueError):
            cg.load_manifest(self._manifest_file({**MANIFEST, "tier": "vibes"}))


class ManifestTests(unittest.TestCase):
    def _manifest_file(self, data):
        import json, tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False,
                                         encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
            return f.name

    def test_missing_keys_rejected(self):
        with self.assertRaises(ValueError):
            cg.load_manifest(self._manifest_file({"repo": "x"}))

    def test_empty_allowed_paths_rejected(self):
        with self.assertRaises(ValueError):
            cg.load_manifest(self._manifest_file({**MANIFEST, "allowed_paths": []}))

    def test_bom_tolerated(self):
        import json, tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False,
                                         encoding="utf-8-sig") as f:
            json.dump(MANIFEST, f, ensure_ascii=False)
            path = f.name
        self.assertEqual(cg.load_manifest(path)["pr"], 1)  # урок A-82: BOM — silent killer


class ExitCodeTests(unittest.TestCase):
    def test_exit_codes_match_law(self):
        self.assertEqual(cg.EXIT, {"PASS": 0, "FAIL": 1, "UNKNOWN": 2, "BLOCKED": 3})


if __name__ == "__main__":
    unittest.main()
