#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Тесты ЗАКОН-СТРАЖ (LAW-03) — чистые функции, без сети.

Запуск: python3 tests/test_law_coverage.py (или python3 -m unittest discover).
Покрывает: analyze_text (маркеры/BOM), classify (все состояния), diff_states
(все события дрейфа + отсутствие ложного красного от UNKNOWN), verdict_of,
build_snapshot (totals-сходимость через DI-подмену), render_md (числа не врут).
"""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import law_coverage as lc  # noqa: E402


def repo(full_name, archived=False, private=False, branch="main"):
    return {"full_name": full_name, "default_branch": branch,
            "archived": archived, "private": private, "fork": False}


BLOCK_TXT = (
    "# AGENTS\n"
    "<!-- PRODUCT-COMPLETION-LAW:BEGIN -->\n"
    "Закон завершённого результата обязателен.\n"
    "<!-- PRODUCT-COMPLETION-LAW:END -->\n"
)
REF_ONLY_TXT = "## PRODUCT-COMPLETION-LAW — обязательный закон завершённого результата\nканон: REPOSITORY_LAW.md\n"
NO_REF_TXT = "# AGENTS\nПравила уборки и лимиты веса.\n"


def fake_fetch_canon(_repo, _branch, _token):
    return BLOCK_TXT, "sha-block", None


def fake_fetch_ref(_repo, _branch, _token):
    return REF_ONLY_TXT, "sha-ref", None


def fake_fetch_noref(_repo, _branch, _token):
    return NO_REF_TXT, "sha-noref", None


def fake_fetch_missing(_repo, _branch, _token):
    return None, None, 404


def mixed_fetcher(name, _branch, _token):
    return {
        "a/block": (BLOCK_TXT, "s1", None),
        "b/ref": (REF_ONLY_TXT, "s2", None),
        "c/noref": (NO_REF_TXT, "s3", None),
        "d/none": (None, None, 404),
        "e/err": (None, None, 503),
    }.get(name, (None, None, 404))


class AnalyzeTextTests(unittest.TestCase):
    def test_block_present(self):
        m = lc.analyze_text(BLOCK_TXT)
        self.assertTrue(m["block"])
        self.assertIn("PRODUCT-COMPLETION-LAW", m["ref_needles"])

    def test_block_only_begin_is_not_block(self):
        m = lc.analyze_text(BLOCK_TXT.replace("PRODUCT-COMPLETION-LAW:END", ""))
        self.assertFalse(m["block"])
        self.assertTrue(m["ref_needles"])

    def test_block_only_end_is_not_block(self):
        m = lc.analyze_text(BLOCK_TXT.replace("PRODUCT-COMPLETION-LAW:BEGIN", ""))
        self.assertFalse(m["block"])

    def test_ref_without_block(self):
        m = lc.analyze_text(REF_ONLY_TXT)
        self.assertFalse(m["block"])
        self.assertIn("PRODUCT-COMPLETION-LAW", m["ref_needles"])
        self.assertIn("REPOSITORY_LAW", m["ref_needles"])

    def test_no_reference(self):
        m = lc.analyze_text(NO_REF_TXT)
        self.assertEqual(m["ref_needles"], [])
        self.assertFalse(m["block"])
        self.assertFalse(m["empty"])

    def test_bom_does_not_hide_first_needle(self):
        # Домашнее правило A-82: BOM не прячет первую иглу.
        m = lc.analyze_text("\ufeff" + REF_ONLY_TXT)
        self.assertIn("PRODUCT-COMPLETION-LAW", m["ref_needles"])

    def test_block_with_bom(self):
        m = lc.analyze_text("\ufeff" + BLOCK_TXT)
        self.assertTrue(m["block"])

    def test_empty_text(self):
        m = lc.analyze_text("")
        self.assertTrue(m["empty"])
        self.assertEqual(m["ref_needles"], [])

    def test_none_text(self):
        m = lc.analyze_text(None)
        self.assertFalse(m["block"])
        self.assertEqual(m["ref_needles"], [])

    def test_russian_needles_both_spellings(self):
        for needle in ("закон завершённого результата", "закон завершенного результата",
                       "Закон завершённого результата", "Закон завершенного результата"):
            self.assertIn(needle, lc.analyze_text(f"ссылка: {needle} (канон)")["ref_needles"])


class ClassifyTests(unittest.TestCase):
    def test_covered_block(self):
        rec = lc.classify(repo("x/a"), BLOCK_TXT, None, "sha")
        self.assertEqual(rec["state"], "COVERED_BLOCK")
        self.assertTrue(lc.is_live_covered(rec))

    def test_covered_ref(self):
        rec = lc.classify(repo("x/b"), REF_ONLY_TXT, None, "sha")
        self.assertEqual(rec["state"], "COVERED_REF")
        self.assertTrue(lc.is_live_covered(rec))

    def test_no_reference(self):
        rec = lc.classify(repo("x/c"), NO_REF_TXT, None, "sha")
        self.assertEqual(rec["state"], "NO_REFERENCE")
        self.assertFalse(lc.is_live_covered(rec))

    def test_no_agents_404(self):
        rec = lc.classify(repo("x/d"), None, 404, None)
        self.assertEqual(rec["state"], "NO_AGENTS")
        self.assertFalse(lc.is_live_covered(rec))

    def test_http_error_is_inaccessible(self):
        rec = lc.classify(repo("x/e"), None, 503, None)
        self.assertEqual(rec["state"], "INACCESSIBLE")
        self.assertFalse(lc.is_live_covered(rec))

    def test_net_string_error_is_unknown(self):
        rec = lc.classify(repo("x/e"), None, "connect timeout", None)
        self.assertEqual(rec["state"], "UNKNOWN_NET")

    def test_archived_covered_is_exception(self):
        rec = lc.classify(repo("x/a", archived=True), BLOCK_TXT, None, "sha")
        self.assertTrue(rec["archived"])
        self.assertTrue(rec["covered_ref"])
        self.assertFalse(lc.is_live_covered(rec))
        self.assertIn("EXCEPTION_ARCHIVED", rec["reason"])

    def test_archived_no_ref(self):
        rec = lc.classify(repo("x/c", archived=True), NO_REF_TXT, None, "sha")
        self.assertEqual(rec["state"], "ARCHIVED_NO_REF")
        self.assertFalse(lc.is_live_covered(rec))

    def test_archived_404(self):
        rec = lc.classify(repo("x/d", archived=True), None, 404, None)
        self.assertEqual(rec["state"], "NO_AGENTS")


class BuildSnapshotTests(unittest.TestCase):
    def _repos(self):
        return [repo("a/block"), repo("b/ref"), repo("c/noref"), repo("d/none"),
                repo("e/err"), repo("f/arch", archived=True)]

    def _snapshot(self, repos, fetcher=mixed_fetcher):
        return lc.build_snapshot("rtynbirf", "owner", repos, None, fetcher=fetcher)

    def test_totals_consistent(self):
        snap = self._snapshot(self._repos())
        t = snap["totals"]
        self.assertEqual(t["repos_total"], 6)
        self.assertEqual(t["live"], 5)
        self.assertEqual(t["archived"], 1)
        self.assertEqual(t["ref_covered"], 2)   # a/block, b/ref
        self.assertEqual(t["block_covered"], 1)  # a/block
        # внутренняя сходимость: live = покрытые + без-ссылки + нет-AGENTS + недоступные
        self.assertEqual(
            t["live"],
            t["ref_covered"] + t["no_reference"] + t["no_agents"] + t["inaccessible_or_net"])

    def test_coverage_strings(self):
        snap = self._snapshot(self._repos())
        self.assertEqual(snap["coverage"]["reference"], "2/5")
        self.assertEqual(snap["coverage"]["block"], "1/5")

    def test_exceptions_and_fork_recorded(self):
        repos = self._repos() + [repo("g/fork", ), repo("h/priv", private=True)]
        snap = self._snapshot(repos, fetcher=lambda n, b, t: fake_fetch_canon(n, b, t))
        self.assertEqual(snap["exceptions"], ["f/arch"])
        rec = next(r for r in snap["repos"] if r["repo"] == "h/priv")
        self.assertTrue(rec["private"])
        self.assertEqual(snap["totals"]["private_invisible_owner_mode"], 1)

    def test_canonical_block_markers_constant(self):
        # канон из REPOSITORY_LAW.md / раскатки LAW-02 не меняется молча
        self.assertEqual(lc.BLOCK_CANON,
                         ("PRODUCT-COMPLETION-LAW:BEGIN", "PRODUCT-COMPLETION-LAW:END"))


def rec(name, archived=False, covered=True, block=False, state=None):
    s = state or ("COVERED_BLOCK" if covered and block else
                  "COVERED_REF" if covered else "NO_REFERENCE")
    return {"repo": name, "branch": "main", "archived": archived, "private": False,
            "fork": False, "agents_sha": "s", "ref_needles": ["PRODUCT-COMPLETION-LAW"] if covered else [],
            "block": block, "covered_ref": covered, "state": s, "reason": ""}


def snap_of(*records):
    return {"schema_version": "1.0", "repos": list(records)}


class DiffStatesTests(unittest.TestCase):
    def test_first_snapshot_no_events(self):
        self.assertEqual(lc.diff_states(None, snap_of(rec("a"))), [])

    def test_noop_is_clean(self):
        events = lc.diff_states(snap_of(rec("a", block=True)), snap_of(rec("a", block=True)))
        self.assertEqual(events, [])

    def test_lost_reference_is_red(self):
        events = lc.diff_states(snap_of(rec("a", covered=True)), snap_of(rec("a", covered=False)))
        self.assertEqual([e["type"] for e in events], ["LOST_REFERENCE"])

    def test_lost_block_is_red(self):
        events = lc.diff_states(snap_of(rec("a", covered=True, block=True)), snap_of(rec("a", covered=True, block=False)))
        self.assertTrue(any(e["type"] == "LOST_BLOCK" for e in events))

    def test_recovered_is_info_only(self):
        events = lc.diff_states(snap_of(rec("a", covered=False)), snap_of(rec("a", covered=True)))
        self.assertEqual([e["type"] for e in events], ["RECOVERED"])
        self.assertNotIn("RECOVERED", lc.RED_EVENTS)

    def test_uncovered_new_is_red_and_covered_new_is_info(self):
        prev = snap_of(rec("old"))
        events = lc.diff_states(prev, snap_of(rec("old"), rec("new1", covered=False)))
        self.assertEqual([e["type"] for e in events], ["UNCOVERED_NEW"])
        events = lc.diff_states(prev, snap_of(rec("old"), rec("new2", covered=True, block=True)))
        self.assertEqual([e["type"] for e in events], ["COVERED_NEW"])

    def test_repo_gone_is_red(self):
        events = lc.diff_states(snap_of(rec("a")), snap_of(rec("b")))
        # "b" — новое живое тело с законом (info), "a" исчезло (красный)
        self.assertEqual(sorted(e["type"] for e in events), ["COVERED_NEW", "REPO_GONE"])
        self.assertIn("REPO_GONE", lc.RED_EVENTS)

    def test_archived_is_info(self):
        events = lc.diff_states(snap_of(rec("a")), snap_of(rec("a", archived=True)))
        self.assertEqual([e["type"] for e in events], ["ARCHIVED"])
        self.assertNotIn("ARCHIVED", lc.RED_EVENTS)

    def test_unarchived_uncovered_is_red(self):
        events = lc.diff_states(snap_of(rec("a", archived=True, covered=False)),
                                snap_of(rec("a", covered=False)))
        self.assertEqual([e["type"] for e in events], ["UNARCHIVED_UNCOVERED"])

    def test_unarchived_covered_is_info(self):
        events = lc.diff_states(snap_of(rec("a", archived=True, covered=True, block=True)),
                                snap_of(rec("a")))
        self.assertEqual([e["type"] for e in events], ["UNARCHIVED_COVERED"])

    def test_unknown_cur_does_not_fabricate_red(self):
        # прошлый срез знал правду, нынешний слеп: красного нет — UNKNOWN ≠ FALSE
        events = lc.diff_states(snap_of(rec("a", covered=True, block=True)),
                                snap_of(rec("a", covered=False, state="INACCESSIBLE")))
        self.assertEqual(events, [])

    def test_unknown_prev_does_not_fabricate_red(self):
        events = lc.diff_states(snap_of(rec("a", covered=False, state="UNKNOWN_NET")),
                                snap_of(rec("a", covered=False)))
        self.assertEqual(events, [])

    def test_no_agents_404_prev_does_not_fabricate_lost(self):
        events = lc.diff_states(snap_of(rec("a", covered=True, state="NO_AGENTS")),
                                snap_of(rec("a", covered=False)))
        self.assertEqual(events, [])

    def test_combined_events(self):
        events = lc.diff_states(
            snap_of(rec("a", covered=True), rec("b", covered=True, block=True), rec("gone")),
            snap_of(rec("a", covered=False), rec("b", covered=True, block=False), rec("c", covered=False)))
        types = sorted(e["type"] for e in events)
        self.assertEqual(types, ["LOST_BLOCK", "LOST_REFERENCE", "REPO_GONE", "UNCOVERED_NEW"])


class VerdictTests(unittest.TestCase):
    def test_drift_on_red_event(self):
        events = [{"type": "LOST_REFERENCE", "repo": "a", "detail": ""}]
        self.assertEqual(lc.verdict_of(events, snap_of(rec("a"))), "DRIFT")

    def test_clean_when_only_info_events(self):
        events = [{"type": "COVERED_NEW", "repo": "n", "detail": ""}]
        cur = snap_of(rec("a"), rec("n", covered=True))
        self.assertEqual(lc.verdict_of(events, cur), "CLEAN")

    def test_blind_when_everything_unreachable(self):
        cur = snap_of(rec("a", state="INACCESSIBLE"), rec("b", state="UNKNOWN_NET"))
        self.assertEqual(lc.verdict_of([], cur), "BLIND")

    def test_not_blind_with_one_alive(self):
        cur = snap_of(rec("a", state="INACCESSIBLE"), rec("b"))
        self.assertEqual(lc.verdict_of([], cur), "CLEAN")


class RenderMdTests(unittest.TestCase):
    def test_md_carries_real_numbers(self):
        repos = [repo("a/block"), repo("b/ref"), repo("c/noref"), repo("f/arch", archived=True)]
        snap = lc.build_snapshot("rtynbirf", "owner", repos, None,
                                 fetcher=lambda n, b, t: {
                                     "a/block": (BLOCK_TXT, "s", None),
                                     "b/ref": (REF_ONLY_TXT, "s", None),
                                     "c/noref": (NO_REF_TXT, "s", None),
                                     "f/arch": (NO_REF_TXT, "s", None),
                                 }[n])
        md = lc.render_md(snap, [], {"status": "MATCH", "reason": "ok"})
        self.assertIn("2/3", md)      # reference
        self.assertIn("1/3", md)      # block
        self.assertIn("Независимый канал", md)
        self.assertIn("Остаточные границы", md)
        self.assertIn("f/arch", md)   # исключение названо, не спрятано
        self.assertIn("c/noref", md)  # красная зона названа


class SnapshotRoundtripTests(unittest.TestCase):
    def test_snapshot_json_serializable_and_reparseable(self):
        repos = [repo("a/block"), repo("c/noref", archived=True)]
        snap = lc.build_snapshot("rtynbirf", "owner", repos, None,
                                 fetcher=lambda n, b, t: {
                                     "a/block": (BLOCK_TXT, "s", None),
                                     "c/noref": (NO_REF_TXT, "s", None),
                                 }[n])
        raw = json.dumps(snap, ensure_ascii=False)
        back = json.loads(raw)
        self.assertEqual(back["totals"]["ref_covered"], snap["totals"]["ref_covered"])
        # снапшот читается сравнителем дрейфа (utf-8-sig против BOM)
        self.assertEqual(lc.diff_states(back, snap), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
