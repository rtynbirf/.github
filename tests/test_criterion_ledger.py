#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Тесты журнала критерия как хеш-цепи (issue #81, Ст. 5) — офлайн.

Запуск: python3 -m unittest discover -s tests -p "test_criterion_ledger.py" -v
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import criterion_ledger as cl  # noqa: E402


def entry(ts="t", pr=1, verdict="PASS"):
    return {"ts": ts, "repo": "rtynbirf/x", "pr": pr, "head_sha": "a" * 40,
            "verdict": verdict, "action": "test", "checks": [], "merged": False,
            "note": ""}


class ChainTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.led = Path(self.td.name) / "l.jsonl"

    def tearDown(self):
        self.td.cleanup()

    def write(self, lines):
        self.led.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def test_fresh_chain_verifies_and_links(self):
        e1 = cl.append_entry(self.led, entry("t1", 1))
        e2 = cl.append_entry(self.led, entry("t2", 2))
        self.assertEqual(cl.verify(self.led), [])
        self.assertEqual((e1["n"], e2["n"]), (1, 2))
        self.assertEqual(e2["prev"], e1["h"])
        self.assertNotEqual(e1["h"], e2["h"])

    def test_seal_excludes_h_only(self):
        e = cl.append_entry(self.led, entry())
        self.assertEqual(cl.seal(e), e["h"])  # печать воспроизводима

    def test_content_tamper_detected(self):
        cl.append_entry(self.led, entry("t1", 1))
        cl.append_entry(self.led, entry("t2", 2, verdict="FAIL"))
        lines = cl.read_lines(self.led)
        d = json.loads(lines[1]); d["verdict"] = "PASS"  # подделка FAIL -> PASS
        lines[1] = json.dumps(d, ensure_ascii=False)
        self.write(lines)
        errs = cl.verify(self.led)
        self.assertTrue(any("печать не сходится" in e for e in errs))

    def test_genesis_prefix_commitment(self):
        # Две несцепленные строки (как текущий main) + первая сцепленная.
        self.write([json.dumps(entry("t0", None), ensure_ascii=False),
                    json.dumps(entry("t00", None, "FAIL"), ensure_ascii=False)])
        e3 = cl.append_entry(self.led, entry("t3", 3))
        self.assertEqual(cl.verify(self.led), [])
        self.assertEqual(e3["n"], 3)
        self.assertEqual(e3["prev"], cl.prefix_seal(cl.read_lines(self.led)[:2]))

    def test_editing_old_prefix_line_breaks_chain(self):
        self.write([json.dumps(entry("t0", None), ensure_ascii=False)])
        cl.append_entry(self.led, entry("t3", 3))
        self.assertEqual(cl.verify(self.led), [])
        lines = cl.read_lines(self.led)
        d = json.loads(lines[0]); d["verdict"] = "FAIL"
        lines[0] = json.dumps(d, ensure_ascii=False)
        self.write(lines)
        self.assertTrue(any("генезис" in e for e in cl.verify(self.led)))

    def test_reorder_detected(self):
        for i in range(3):
            cl.append_entry(self.led, entry(f"t{i}", i + 1))
        lines = cl.read_lines(self.led)
        lines[1], lines[2] = lines[2], lines[1]
        self.write(lines)
        self.assertNotEqual(cl.verify(self.led), [])

    def test_h_without_prev_detected(self):
        cl.append_entry(self.led, entry())
        lines = cl.read_lines(self.led)
        d = json.loads(lines[0]); d2 = dict(d); d2.pop("prev"); d2["n"] = 1
        lines.append(json.dumps(d2, ensure_ascii=False))
        self.write(lines)
        self.assertTrue(any("h без prev" in e for e in cl.verify(self.led)))

    def test_unchained_after_chain_start_detected(self):
        cl.append_entry(self.led, entry())
        with open(self.led, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry("x", 9), ensure_ascii=False) + "\n")
        self.assertTrue(any("после начала цепи без печати" in e
                            for e in cl.verify(self.led)))

    def test_shifted_n_detected(self):
        cl.append_entry(self.led, entry("t1", 1))
        cl.append_entry(self.led, entry("t2", 2))
        lines = cl.read_lines(self.led)
        d = json.loads(lines[1]); d["n"] = 5
        d["h"] = cl.seal(d)  # печать честная, но n сдвинут
        lines[1] = json.dumps(d, ensure_ascii=False)
        self.write(lines)
        self.assertTrue(any("n=" in e and "позиция" in e for e in cl.verify(self.led)))

    def test_duplicate_seal_detected(self):
        e1 = cl.append_entry(self.led, entry("t1", 1))
        lines = cl.read_lines(self.led)
        dup = dict(e1); dup["n"] = 2; dup["prev"] = e1["h"]; dup["h"] = e1["h"]
        lines.append(json.dumps(dup, ensure_ascii=False))
        self.write(lines)
        self.assertTrue(any("дубликат печати" in e for e in cl.verify(self.led)))

    def test_append_refuses_broken_ledger(self):
        cl.append_entry(self.led, entry())
        with open(self.led, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry("x", 9), ensure_ascii=False) + "\n")
        with self.assertRaises(ValueError):
            cl.append_entry(self.led, entry("y", 10))

    def test_broken_json_detected(self):
        self.write(["{битый"])
        self.assertTrue(any("битый JSON" in e for e in cl.verify(self.led)))

    def test_missing_required_fields_detected(self):
        self.write([json.dumps({"ts": "t"}, ensure_ascii=False)])
        self.assertTrue(any("обязательных полей" in e for e in cl.verify(self.led)))

    def test_bom_tolerated(self):
        cl.append_entry(self.led, entry())
        raw = self.led.read_text(encoding="utf-8")
        self.led.write_text("\ufeff" + raw, encoding="utf-8")  # BOM
        self.assertEqual(cl.verify(self.led), [])  # урок A-82

    def test_selftest_cli_green(self):
        import subprocess
        r = subprocess.run(
            [sys.executable, str(ROOT / "tools" / "criterion_ledger.py"),
             "--selftest"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("САМОТЕСТ: PASS", r.stdout)

    def test_verify_cli_exit_codes(self):
        import subprocess
        # Несуществующий журнал = пустая летопись = цел (паттерн witness).
        missing = subprocess.run(
            [sys.executable, str(ROOT / "tools" / "criterion_ledger.py"),
             "--verify", str(Path(self.td.name) / "none.jsonl")],
            capture_output=True, text=True)
        self.assertEqual(missing.returncode, 0, missing.stdout + missing.stderr)
        self.led.write_text("", encoding="utf-8")
        empty = subprocess.run(
            [sys.executable, str(ROOT / "tools" / "criterion_ledger.py"),
             "--verify", str(self.led)], capture_output=True, text=True)
        self.assertEqual(empty.returncode, 0)  # пустой журнал = цел


class RealLedgerTests(unittest.TestCase):
    """Главный журнал репо: 67-строчный генезис-префикс валиден."""

    def test_repository_ledger_verifies_as_genesis_prefix(self):
        path = ROOT / "criterion_ledger.jsonl"
        if not path.exists():
            self.skipTest("журнала нет в этом окружении")
        self.assertEqual(cl.verify(path), [])


if __name__ == "__main__":
    unittest.main()
