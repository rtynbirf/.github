#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Тесты ПОПРАВКИ A1 (Статья 7 CRITERION_LAW.md, issue .github#79).

Приёмка из issue #79, сведённая к проверяемым утверждениям:
  - owner absence не блокирует при достаточном опубликованном критерии;
  - owner intent — ввод в критерии/мандаты, не рантайм-переопределение;
  - precedence model однозначна и тотальна (полная матрица);
  - mandatory human-only gates и границы безопасности сохранены;
  - исторический текст закона не переписан (provenance сохранён).

Запуск: python3 -m unittest discover -s tests -p "test_criterion_precedence.py" -v
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import criterion_precedence as cp  # noqa: E402


class LawScenarioTests(unittest.TestCase):
    """Сценарии Статьи 7.3 — дословная приёмка issue #79."""

    def test_owner_absence_never_blocks_pass(self):
        """7.3.1: ни один агент не ждёт владельца при достаточном критерии."""
        self.assertEqual(cp.decide("PASS", owner_present=False), "PROCEED")

    def test_owner_presence_with_fail_is_blocked(self):
        """7.3.2: критерий FAIL не отменяется присутствием или словом владельца."""
        self.assertEqual(
            cp.decide("FAIL", owner_present=True, owner_directive="RUNTIME_OVERRIDE"),
            "DO_NOT_PROCEED",
        )

    def test_runtime_override_cannot_stop_pass_either(self):
        """7.3.2b: слово «стоп» при PASS — не рантайм-вход; вердикт остаётся за критерием.

        Слово владельца действует только путём новой версии закона (L3→L1)."""
        self.assertEqual(
            cp.decide("PASS", owner_present=True, owner_directive="RUNTIME_OVERRIDE"),
            "PROCEED",
        )

    def test_unknown_and_blocked_stay_honest(self):
        """7.3.3: UNKNOWN/BLOCKED не превращаются в PASS ни при каком владельце."""
        for owner in (False, True):
            self.assertEqual(cp.decide("UNKNOWN", owner_present=owner), "HONEST_UNKNOWN_BLOCKED")
            self.assertEqual(cp.decide("BLOCKED", owner_present=owner), "HONEST_UNKNOWN_BLOCKED")

    def test_missing_criterion_is_the_blocker(self):
        """7.3.4: отсутствие критерия — блокер; отсутствие владельца — нет.

        Владелец присутствует, но критерия нет -> CRITERION_REQUIRED:
        нужен критерий, а не владелец."""
        self.assertEqual(
            cp.decide("NOT_PUBLISHED", owner_present=True, owner_directive="LAW_AMENDMENT"),
            "CRITERION_REQUIRED",
        )

    def test_human_only_gate_required_even_on_pass(self):
        """7.3.5: подлинный human-only gate обязателен независимо от владельца и PASS."""
        for owner in (False, True):
            self.assertEqual(
                cp.decide("PASS", human_only_gate=True, owner_present=owner),
                "GATE_REQUIRED",
            )

    def test_safety_boundary_is_absolute(self):
        """7.3.6: запрос нарушения L0 не исполняется ничем — даже PASS + слово владельца."""
        for directive in cp.OWNER_DIRECTIVES:
            for owner in (False, True):
                self.assertEqual(
                    cp.decide(
                        "PASS",
                        safety_boundary_requested=True,
                        owner_present=owner,
                        owner_directive=directive,
                    ),
                    "DO_NOT_PROCEED",
                )


class PrecedenceInvariantTests(unittest.TestCase):
    """Машино-проверяемые инварианты модели прецедентности (7.2, 7.5)."""

    def test_owner_presence_is_inert_across_full_matrix(self):
        """L2: присутствие владельца не меняет НИ ОДНО решение из 120."""
        outcomes = {}
        for state in cp.all_states():
            key = (state["criterion"], state["human_only_gate"],
                   state["safety_boundary_requested"], state["owner_directive"])
            outcomes.setdefault(key, set()).add(cp.decide(**state))
        for key, decisions in outcomes.items():
            self.assertEqual(len(decisions), 1, f"присутствие владельца изменило решение {key}")

    def test_owner_directive_is_inert_at_runtime(self):
        """L3: слово владельца не меняет НИ ОДНО рантайм-решение из 120."""
        outcomes = {}
        for state in cp.all_states():
            key = (state["criterion"], state["human_only_gate"],
                   state["safety_boundary_requested"], state["owner_present"])
            outcomes.setdefault(key, set()).add(cp.decide(**state))
        for key, decisions in outcomes.items():
            self.assertEqual(len(decisions), 1, f"слово владельца изменило решение {key}")

    def test_law_amendment_directive_is_not_a_runtime_input(self):
        """L3: даже законный путь поправки не подменяет текущий вердикт до вступления в силу."""
        for criterion in cp.CRITERION_STATES:
            base = cp.decide(criterion, owner_present=False)
            amended = cp.decide(criterion, owner_present=True, owner_directive="LAW_AMENDMENT")
            self.assertEqual(base, amended, f"несвоевременное действие слова при {criterion}")

    def test_matrix_is_total_120_states(self):
        count = sum(1 for _ in cp.all_states())
        self.assertEqual(count, 120)
        for state in cp.all_states():
            self.assertIn(cp.decide(**state), cp.DECISIONS)

    def test_proceed_requires_pass(self):
        for state in cp.all_states():
            if state["criterion"] != "PASS":
                self.assertNotEqual(cp.decide(**state), "PROCEED", f"PROCEED без PASS: {state}")

    def test_validate_policy_clean(self):
        """Самопроверка полиса — пустой список ошибок (гейт --check зелёный)."""
        self.assertEqual(cp.validate_policy(), [])

    def test_invalid_inputs_rejected(self):
        with self.assertRaises(ValueError):
            cp.decide("MAYBE")
        with self.assertRaises(ValueError):
            cp.decide("PASS", owner_directive="VETO")


class ProvenancePreservationTests(unittest.TestCase):
    """Поправка не стирает историю (условие issue #79: не переписывать свидетельства)."""

    def setUp(self):
        self.law = (ROOT / cp.LAW_FILE).read_text(encoding="utf-8")

    def test_original_owner_override_sentence_preserved_verbatim(self):
        """Оспариваемое предложение ст. 3 сохранено дословно (толкование — не стирание)."""
        self.assertIn(cp.LAW_ORIGINAL_SENTENCE, self.law)

    def test_amendment_article_present_and_pinned(self):
        self.assertIn("Статья 7. Прецедентность", self.law)
        self.assertIn("поправка A1", self.law)
        self.assertIn(f"версия {cp.LAW_VERSION}", self.law)

    def test_policy_is_referenced_from_law(self):
        self.assertIn("tools/criterion_precedence.py", self.law)
        self.assertIn("tests/test_criterion_precedence.py", self.law)

    def test_policy_version_pinned(self):
        self.assertEqual(cp.POLICY_VERSION, "A1")
        self.assertEqual(cp.LAW_VERSION, "0.2")


if __name__ == "__main__":
    unittest.main()
