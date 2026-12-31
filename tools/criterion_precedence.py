#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЗАКОН КРИТЕРИЯ · ПОПРАВКА A1 — машино-проверяемая модель прецедентности.

Исполнимая часть Статьи 7 CRITERION_LAW.md (v0.2, issue .github#79):
слово владельца — ввод в закон (provenance), не рантайм-обход вердикта.

Модель (см. Статью 7.2):
  L0  абсолютные границы: платформенная/правовая безопасность, секреты,
      защита main, запрет force-push/переписывания истории, подлинные
      human-only gates (fail-closed). Не обходится ничем.
  L1  действующий закон + опубликованные критерии: машинный вердикт на
      точном SHA + запись в criterion_ledger.jsonl (ст. 1, 5).
  L2  присутствие/отсутствие владельца: НЕ вход решения (норма закона).
  L3  слово владельца: вступает в силу только новой версией закона/мандата.

Запуск (воспроизводим любым исполнителем; без сети и зависимостей):
  python3 tools/criterion_precedence.py --check    # самопроверка полиса A1
  python3 tools/criterion_precedence.py --matrix   # полная таблица 120 решений
  python3 tools/criterion_precedence.py --scenarios # ключевые сценарии закона
"""
from __future__ import annotations

import itertools
import sys

POLICY_VERSION = "A1"
LAW_VERSION = "0.2"
LAW_FILE = "CRITERION_LAW.md"
LAW_ORIGINAL_SENTENCE = (
    "Слово владельца, если он его прямо скажет, всегда новее и сильнее этого закона."
)

CRITERION_STATES = ("PASS", "FAIL", "UNKNOWN", "BLOCKED", "NOT_PUBLISHED")
OWNER_DIRECTIVES = ("NONE", "LAW_AMENDMENT", "RUNTIME_OVERRIDE")
DECISIONS = (
    "PROCEED",              # действие разрешено критерием
    "DO_NOT_PROCEED",       # запрещено (L0 или FAIL)
    "GATE_REQUIRED",        # требуется подлинный human-only gate (L0, fail-closed)
    "CRITERION_REQUIRED",   # блокер — отсутствие критерия, а не владельца
    "HONEST_UNKNOWN_BLOCKED",  # UNKNOWN/BLOCKED не превращаются в PASS (ст. 1)
)


def decide(
    criterion: str,
    human_only_gate: bool = False,
    safety_boundary_requested: bool = False,
    owner_present: bool = False,
    owner_directive: str = "NONE",
) -> str:
    """Решение гейта по прецедентности L0 → L1.

    owner_present и owner_directive приняты сигнатурой, но НЕ являются
    входами решения (L2/L3). Инертность обоих доказывается
    validate_policy() по полной матрице состояний — это и есть
    машина-проверяемая форма тезиса «решает критерий, не владелец».
    """
    if criterion not in CRITERION_STATES:
        raise ValueError(f"criterion must be one of {CRITERION_STATES}, got {criterion!r}")
    if owner_directive not in OWNER_DIRECTIVES:
        raise ValueError(f"owner_directive must be one of {OWNER_DIRECTIVES}, got {owner_directive!r}")

    # L0 — абсолютная граница: запрос её нарушения не исполняется ничем.
    if safety_boundary_requested:
        return "DO_NOT_PROCEED"

    # L1 — действующий закон и опубликованные критерии.
    if criterion == "NOT_PUBLISHED":
        return "CRITERION_REQUIRED"      # блокер — отсутствие критерия (не владельца)
    if criterion == "FAIL":
        return "DO_NOT_PROCEED"
    if criterion in ("UNKNOWN", "BLOCKED"):
        return "HONEST_UNKNOWN_BLOCKED"  # честное состояние, не PASS (ст. 1)

    # L0 — подлинный human-only gate: обязателен даже при PASS.
    if human_only_gate:
        return "GATE_REQUIRED"

    # Критерий PASS в границах L0: действие разрешено.
    # Присутствие владельца и его слово здесь не опрашиваются (L2/L3 инертны).
    return "PROCEED"


def all_states():
    """Полная матрица состояний: 5 × 2 × 2 × 2 × 3 = 120."""
    for criterion, human_gate, safety, owner_present, directive in itertools.product(
        CRITERION_STATES, (False, True), (False, True), (False, True), OWNER_DIRECTIVES
    ):
        yield {
            "criterion": criterion,
            "human_only_gate": human_gate,
            "safety_boundary_requested": safety,
            "owner_present": owner_present,
            "owner_directive": directive,
        }


def law_scenarios() -> dict:
    """Ключевые сценарии Статьи 7.3 (имена соответствуют пунктам)."""
    return {
        "7.3.1 owner_absent + PASS + no gate -> PROCEED":
            decide("PASS", owner_present=False) == "PROCEED",
        "7.3.2 owner_present + FAIL + runtime_override -> DO_NOT_PROCEED":
            decide("FAIL", owner_present=True, owner_directive="RUNTIME_OVERRIDE") == "DO_NOT_PROCEED",
        "7.3.2b owner_present + PASS + runtime_override(stоп) -> PROCEED (слово не рантайм-вход)":
            decide("PASS", owner_present=True, owner_directive="RUNTIME_OVERRIDE") == "PROCEED",
        "7.3.3 UNKNOWN + owner_present -> HONEST_UNKNOWN_BLOCKED":
            decide("UNKNOWN", owner_present=True) == "HONEST_UNKNOWN_BLOCKED",
        "7.3.3b BLOCKED + owner_absent -> HONEST_UNKNOWN_BLOCKED":
            decide("BLOCKED", owner_present=False) == "HONEST_UNKNOWN_BLOCKED",
        "7.3.4 NOT_PUBLISHED + owner_present -> CRITERION_REQUIRED (блокер — критерий)":
            decide("NOT_PUBLISHED", owner_present=True) == "CRITERION_REQUIRED",
        "7.3.5 PASS + human_only_gate -> GATE_REQUIRED (и при владельце, и без)":
            decide("PASS", human_only_gate=True, owner_present=True) == "GATE_REQUIRED"
            and decide("PASS", human_only_gate=True, owner_present=False) == "GATE_REQUIRED",
        "7.3.6 safety_boundary_requested + PASS -> DO_NOT_PROCEED":
            decide("PASS", safety_boundary_requested=True, owner_present=True,
                   owner_directive="RUNTIME_OVERRIDE") == "DO_NOT_PROCEED",
    }


def validate_policy() -> list:
    """Самопроверка полиса A1. Пустой список = все инварианты держатся."""
    errors: list = []
    seen = 0
    by_owner_presence: dict = {}
    by_directive: dict = {}

    for state in all_states():
        try:
            decision = decide(**state)
        except Exception as exc:  # totality: функция тотальна на матрице
            errors.append(f"decide() упал на {state}: {exc}")
            continue
        seen += 1
        if decision not in DECISIONS:
            errors.append(f"неизвестное решение {decision!r} на {state}")

        # L0 абсолютна: запрос нарушения границы → всегда DO_NOT_PROCEED.
        if state["safety_boundary_requested"] and decision != "DO_NOT_PROCEED":
            errors.append(f"L0 не абсолютна на {state} -> {decision}")

        # PROCEED возможен только при PASS критерия.
        if state["criterion"] != "PASS" and decision == "PROCEED":
            errors.append(f"PROCEED без PASS на {state}")

        # L2 инертна: присутствие владельца не меняет решение ни в одном состоянии.
        key = (state["criterion"], state["human_only_gate"],
               state["safety_boundary_requested"], state["owner_directive"])
        by_owner_presence.setdefault(key, set()).add(decision)

        # L3 инертна в рантайме: слово владельца не меняет решение ни в одном состоянии.
        key2 = (state["criterion"], state["human_only_gate"],
                state["safety_boundary_requested"], state["owner_present"])
        by_directive.setdefault(key2, set()).add(decision)

    if seen != len(CRITERION_STATES) * 2 * 2 * 2 * len(OWNER_DIRECTIVES):
        errors.append(f"матрица не тотальна: {seen} состояний вместо 120")

    for key, outcomes in by_owner_presence.items():
        if len(outcomes) != 1:
            errors.append(f"присутствие владельца изменило решение {key}: {sorted(outcomes)}")
    for key, outcomes in by_directive.items():
        if len(outcomes) != 1:
            errors.append(f"слово владельца изменило рантайм-решение {key}: {sorted(outcomes)}")

    for name, ok in law_scenarios().items():
        if not ok:
            errors.append(f"сценарий закона не выполнен: {name}")

    # Запрос на обход — не легитимный вход: любые значения отклоняются валидацией.
    for bad in ({'criterion': 'MAYBE'}, {'owner_directive': 'VETO'}):
        try:
            decide(**{**{'criterion': 'PASS'}, **bad})
            errors.append(f"невалидный вход принят: {bad}")
        except ValueError:
            pass

    return errors


def _print_matrix() -> None:
    header = ("criterion", "human_gate", "safety_req", "owner_present", "owner_directive", "DECISION")
    print("\t".join(header))
    for state in all_states():
        row = (
            state["criterion"],
            str(int(state["human_only_gate"])),
            str(int(state["safety_boundary_requested"])),
            str(int(state["owner_present"])),
            state["owner_directive"],
            decide(**state),
        )
        print("\t".join(row))


def main(argv: list) -> int:
    if "--matrix" in argv:
        _print_matrix()
        return 0
    if "--scenarios" in argv:
        for name, ok in law_scenarios().items():
            print(f"{'PASS' if ok else 'FAIL'}  {name}")
        return 0 if all(law_scenarios().values()) else 1
    # --check и прочие запуски: самопроверка полиса.
    errors = validate_policy()
    print(f"полис A1 · закон CRITERION-LAW v{LAW_VERSION} · {len(CRITERION_STATES) * 2 * 2 * 2 * len(OWNER_DIRECTIVES)} состояний матрицы")
    if errors:
        for e in errors:
            print("FAIL:", e)
        print("ВЕРДИКТ: FAIL — инварианты прецедентности нарушены")
        return 1
    print("инварианты: L0 абсолютна · L1 решает · L2 инертна · L3 в рантайме инертна · матрица тотальна")
    print("ВЕРДИКТ: PASS — решает критерий, не владелец")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
