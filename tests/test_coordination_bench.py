#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Тесты КООРДИНАЦИОННОГО ЗАМЕРА (issue #83) — офлайн, без сети.

Калибровка по сырой ленте (2026-12-31): слияние PR = action="merged";
PushEvent не отдаёт size/commits — метрики коммитов нет (UNKNOWN).
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import coordination_bench as cb  # noqa: E402


def ev(t, ts, repo="r/x", action=None):
    payload = {"action": action} if action else {}
    return {"type": t, "created_at": ts, "repo": {"name": repo},
            "payload": payload}


EVENTS = [
    ev("IssueCommentEvent", "2026-12-30T10:00:00Z", "r/a"),
    ev("IssueCommentEvent", "2026-12-30T11:00:00Z", "r/a"),
    ev("PullRequestEvent", "2026-12-30T12:00:00Z", "r/a", action="merged"),
    ev("PullRequestEvent", "2026-12-30T13:00:00Z", "r/b", action="closed"),
    ev("PullRequestReviewEvent", "2026-12-30T14:00:00Z", "r/b"),
    ev("PushEvent", "2026-12-31T09:00:00Z", "r/b"),
    ev("CreateEvent", "2026-12-31T10:00:00Z", "r/c"),
    ev("WatchEvent", "2026-12-31T11:00:00Z", "r/c"),
]


class AggregateTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.ledger = Path(self.td.name) / "l.jsonl"
        self.ledger.write_text("\n".join([
            json.dumps({"ts": "2026-12-30T10:30:00Z", "verdict": "PASS"}),
            json.dumps({"ts": "2026-12-31T08:00:00Z", "verdict": "PASS"}),
            json.dumps({"ts": "2026-12-01T00:00:00Z", "verdict": "PASS"}),  # вне окна
            json.dumps({"ts": "2026-12-31T10:00:00Z", "verdict": "FAIL"}),
        ]) + "\n", encoding="utf-8")
        self.snap = cb.make_snapshot(EVENTS, cb.read_ledger_verdicts(self.ledger))
        self.agg = self.snap["aggregates"]

    def tearDown(self):
        self.td.cleanup()

    def test_window_min_max(self):
        self.assertEqual(self.agg["window"], {"from": "2026-12-30T10:00:00Z",
                                              "to": "2026-12-31T11:00:00Z"})

    def test_coordination_events(self):
        # 2 комментария + 2 PR + 1 ревью = 5; WatchEvent не координация.
        self.assertEqual(self.agg["coordination_events"], 5)

    def test_production_events(self):
        self.assertEqual(self.agg["production_events"], 2)

    def test_ratio(self):
        self.assertEqual(self.agg["coordination_to_production"], 2.5)

    def test_merged_prs_by_action_merged(self):
        # Калибровка: merged = action="merged"; closed не считается.
        self.assertEqual(self.agg["merged_prs"], 1)

    def test_no_commits_metric_feed_does_not_provide(self):
        # Лента не отдаёт size/commits — метрики коммитов нет вовсе.
        self.assertNotIn("commits_pushed", self.agg)

    def test_distinct_repos(self):
        self.assertEqual(self.agg["distinct_repos"], 3)

    def test_verdicts_in_window(self):
        self.assertEqual(self.agg["verdicts_in_window"], 3)

    def test_main_metric(self):
        self.assertEqual(self.agg["coordination_actions_per_verdict"],
                         round(5 / 3, 2))

    def test_aggregates_reproducible_from_digests(self):
        recomputed = cb.aggregate(self.snap["digests"],
                                  cb.read_ledger_verdicts(self.ledger))
        self.assertEqual(recomputed, self.agg)

    def test_digest_is_compact_four_fields(self):
        d = self.snap["digests"][0]
        self.assertEqual(set(d), {"t", "r", "ts", "a"})

    def test_empty_sample_honest_zeros(self):
        a = cb.aggregate([], [])
        self.assertEqual(a["events_fetched"], 0)
        self.assertIsNone(a["coordination_actions_per_verdict"])
        self.assertIsNone(a["coordination_to_production"])

    def test_no_verdicts_gives_none_metric(self):
        a = cb.aggregate(list(self.snap["digests"]), [])
        self.assertEqual(a["verdicts_in_window"], 0)
        self.assertIsNone(a["coordination_actions_per_verdict"])


class CompareAndRenderTests(unittest.TestCase):
    def setUp(self):
        self.agg = cb.aggregate([cb.digest_event(e) for e in EVENTS])

    def test_delta_int_and_none(self):
        new = dict(self.agg, comments=self.agg["comments"] + 2,
                   coordination_actions_per_verdict=None)
        d = cb.compare(self.agg, new)
        self.assertEqual(d["comments"], 2)
        self.assertIsNone(d["coordination_actions_per_verdict"])

    def test_render_contains_numbers(self):
        md = cb.render_md({"fetched_at": "t", "source": "s"}, self.agg)
        self.assertIn("Координационных действий на вердикт", md)
        self.assertIn("OBSERVED", md)
        self.assertIn("UNKNOWN", md)
        self.assertIn(str(self.agg["coordination_events"]), md)  # числа не врут

    def test_render_push_boundary_stated(self):
        md = cb.render_md({"fetched_at": "t", "source": "s"}, self.agg)
        self.assertIn("коммиты UNKNOWN", md)

    def test_render_delta_section(self):
        d = cb.compare(self.agg, dict(self.agg, merged_prs=self.agg["merged_prs"] + 1))
        md = cb.render_md({"fetched_at": "t", "source": "s"}, self.agg, d)
        self.assertIn("Сверка с предыдущим снимком", md)
        self.assertIn("+1", md)


class LedgerReadingTests(unittest.TestCase):
    def test_bom_tolerated(self):
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False,
                                         encoding="utf-8-sig") as f:
            f.write(json.dumps({"ts": "2026-12-30T10:00:00Z"}) + "\n")
            path = f.name
        self.assertEqual(cb.read_ledger_verdicts(path),
                         ["2026-12-30T10:00:00Z"])  # урок A-82

    def test_missing_file_empty(self):
        self.assertEqual(cb.read_ledger_verdicts("/nonexistent.jsonl"), [])

    def test_repository_ledger_readable(self):
        path = ROOT / "criterion_ledger.jsonl"
        if not path.exists():
            self.skipTest("журнала нет в этом окружении")
        self.assertTrue(cb.read_ledger_verdicts(path))


class CliTests(unittest.TestCase):
    def test_selftest_green(self):
        r = subprocess.run(
            [sys.executable, str(ROOT / "tools" / "coordination_bench.py"),
             "--selftest"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("САМОТЕСТ: PASS", r.stdout)

    def test_snapshot_recompute_and_report_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            snap_path = Path(td) / "snap.json"
            rep_path = Path(td) / "rep.md"
            led_path = Path(td) / "l.jsonl"
            led_path.write_text(json.dumps({"ts": "2026-12-30T12:00:00Z"}) + "\n",
                                encoding="utf-8")
            snap = cb.make_snapshot(EVENTS, ["2026-12-30T12:00:00Z"])
            snap_path.write_text(json.dumps(snap, ensure_ascii=False), encoding="utf-8")
            r = subprocess.run(
                [sys.executable, str(ROOT / "tools" / "coordination_bench.py"),
                 "--snapshot", str(snap_path), "--ledger", str(led_path),
                 "--report", str(rep_path)],
                capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            md = rep_path.read_text(encoding="utf-8")
            self.assertIn("Silo-Bench", md)
            reloaded = json.loads(snap_path.read_text(encoding="utf-8"))
            self.assertEqual(reloaded["aggregates"]["verdicts_in_window"], 1)


if __name__ == "__main__":
    unittest.main()
