#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЗАКОН КРИТЕРИЯ · Ст. 5 — журнал критерия как хеш-цепь (issue #81).

Пробел: criterion_ledger.jsonl был append-only по обещанию, но без
механической связи записей — слабее летописей дома (witness-protocol/
ledger.py вяжет свидетельства цепью SHA-256; dm/ledger.jsonl несёт
prev+h). Этот инструмент закрывает разрыв, НЕ переписывая историю:

- существующие строки (без n/prev/h) — генезис-префикс: они не
  трогаются, но обязуются в цепь: prev первой сцепленной записи =
  SHA-256 байтов всего префикса; правка любой старой строки рвёт цепь;
- каждая новая запись: n (порядковый с 1), prev (печать предыдущей
  сцепленной), h = SHA-256 канонического JSON записи без самого h
  (canonical — как в witness-protocol/ledger.py: sort_keys,
  ensure_ascii=False, компактные разделители);
- verify отклоняет: битый JSON, отсутствие обязательных полей,
  разрыв цепи, несовпадание печати с содержимым, повторный/сдвинутый n,
  h без prev (и наоборот), запись после начала цепи без печати,
  дубликат печати.

Запуск:
  python3 tools/criterion_ledger.py --verify [criterion_ledger.jsonl]
  python3 tools/criterion_ledger.py --append entry.json --ledger FILE
  python3 tools/criterion_ledger.py --selftest

Выход verify: 0 — ЦЕПЬ ЦЕЛА · 1 — РАЗРЫВ/НЕСВЕРЯЕМО.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

DEFAULT_LEDGER = Path(__file__).resolve().parents[1] / "criterion_ledger.jsonl"
REQUIRED = ("ts", "repo", "verdict")


def canon(value) -> str:
    """Канонический JSON — паттерн witness-protocol/ledger.py."""
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"))


def seal(entry: dict) -> str:
    """Печать записи: SHA-256 канонического JSON без самого поля h."""
    return hashlib.sha256(
        canon({k: v for k, v in entry.items() if k != "h"}).encode("utf-8")
    ).hexdigest()


def read_lines(path) -> list:
    """Строки журнала; utf-8-sig — BOM-толерантность (урок A-82)."""
    text = Path(path).read_text(encoding="utf-8-sig")
    return [ln for ln in text.split("\n") if ln.strip()]


def prefix_seal(lines: list) -> str:
    """Генезис-обязательство: печать байтов несцепленного префикса."""
    return hashlib.sha256(
        "".join(ln + "\n" for ln in lines).encode("utf-8")
    ).hexdigest()


def verify(path=DEFAULT_LEDGER) -> list:
    """Все проверки цепи; пустой список ошибок = ЦЕПЬ ЦЕЛА.

    Несуществующий или пустой журнал — цел (пустая летопись, как в
    witness-protocol/ledger.py): цепь ещё не начата.
    """
    if not Path(path).exists():
        return []
    errors: list = []
    lines = read_lines(path)
    entries = []
    for i, ln in enumerate(lines, 1):
        try:
            e = json.loads(ln)
        except json.JSONDecodeError as ex:
            errors.append(f"строка {i}: битый JSON — {ex}")
            entries.append(None)
            continue
        missing = [k for k in REQUIRED if k not in e]
        if missing:
            errors.append(f"строка {i}: нет обязательных полей {missing}")
        entries.append(e)

    chained_idx = [i for i, e in enumerate(entries)
                   if e is not None and "h" in e and "prev" in e]
    half_chained = [i for i, e in enumerate(entries)
                    if e is not None and ("h" in e) != ("prev" in e)]
    for i in half_chained:
        errors.append(f"строка {i + 1}: h без prev или prev без h")
    if not chained_idx:
        return errors  # цепь ещё не начата: префикс валиден сам по себе

    first = chained_idx[0]
    # После начала цепи каждая запись обязана быть сцепленной.
    for i in range(first + 1, len(entries)):
        if i not in chained_idx and i not in half_chained:
            errors.append(f"строка {i + 1}: запись после начала цепи без печати")

    prev_h = None
    seen_seals = set()
    for i in chained_idx:
        e = entries[i]
        if e.get("n") != i + 1:
            errors.append(f"строка {i + 1}: n={e.get('n')!r} ≠ позиция {i + 1}")
        if seal(e) != e["h"]:
            errors.append(f"строка {i + 1}: печать не сходится с содержимым")
        if e["h"] in seen_seals:
            errors.append(f"строка {i + 1}: дубликат печати")
        seen_seals.add(e["h"])
        expected_prev = prev_h if prev_h is not None else prefix_seal(lines[:i])
        if e["prev"] != expected_prev:
            what = ("генезис-обязательство префикса" if prev_h is None
                    else "печать предыдущей записи")
            errors.append(f"строка {i + 1}: разрыв цепи ({what})")
        prev_h = e["h"]
    return errors


def append_entry(ledger_path, entry: dict) -> dict:
    """Append-only запись с печатью; только поверх целой цепи."""
    if not Path(ledger_path).exists():
        lines, entries = [], []
    else:
        lines = read_lines(ledger_path)
        entries = [json.loads(ln) for ln in lines]
    # Хирургия запрещена: append возможен только если текущий журнал верифицируется.
    problems = verify(ledger_path) if Path(ledger_path).exists() else []
    if problems:
        raise ValueError("журнал не верифицируется — append запрещён: "
                         + "; ".join(problems[:3]))
    last_chained = [e for e in entries if "h" in e and "prev" in e]
    first_chained = next((i for i, e in enumerate(entries)
                          if "h" in e and "prev" in e), None)
    if first_chained is not None:
        # Если цепь начата, все записи после её начала обязаны быть сцеплены.
        for i in range(first_chained + 1, len(entries)):
            if "h" not in entries[i]:
                raise ValueError(f"строка {i + 1}: несцепленная запись после "
                                 "начала цепи — сначала почините журнал")
        prev = entries[-1]["h"] if "h" in entries[-1] else last_chained[-1]["h"]
    else:
        prev = prefix_seal(lines)
    entry = dict(entry)
    entry["n"] = len(entries) + 1
    entry["prev"] = prev
    entry["h"] = seal(entry)
    with open(ledger_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def _selftest() -> int:
    """Векторы подделок: прибор обязан поймать каждый класс."""
    import tempfile
    ok = True

    def check(name, cond):
        nonlocal ok
        print(("PASS  " if cond else "FAIL  ") + name)
        ok = ok and cond

    with tempfile.TemporaryDirectory() as td:
        led = Path(td) / "l.jsonl"
        # 1. Свежий журнал: две сцепленные записи -> verify чист.
        e1 = append_entry(led, {"ts": "t1", "repo": "r", "pr": 1,
                                "verdict": "PASS", "checks": [], "merged": False})
        e2 = append_entry(led, {"ts": "t2", "repo": "r", "pr": 2,
                                "verdict": "FAIL", "checks": [], "merged": False})
        check("свежая цепь верифицируется", verify(led) == [])
        check("n последовательны", e1["n"] == 1 and e2["n"] == 2)
        check("prev связывает записи", e2["prev"] == e1["h"])

        # 2. Подделка содержимого без обновления печати.
        lines = read_lines(led)
        d = json.loads(lines[1]); d["verdict"] = "PASS"
        lines[1] = json.dumps(d, ensure_ascii=False)
        led.write_text("\n".join(lines) + "\n", encoding="utf-8")
        check("подделка поля поймана", any("печать не сходится" in e for e in verify(led)))

        # 3. Генезис-префикс: 2 несцепленные строки + сцепленная запись.
        led2 = Path(td) / "l2.jsonl"
        led2.write_text(
            json.dumps({"ts": "t0", "repo": "r", "pr": None, "verdict": "PASS",
                        "checks": []}, ensure_ascii=False) + "\n"
            + json.dumps({"ts": "t00", "repo": "r", "pr": None, "verdict": "FAIL",
                          "checks": []}, ensure_ascii=False) + "\n",
            encoding="utf-8")
        e3 = append_entry(led2, {"ts": "t3", "repo": "r", "pr": 3,
                                 "verdict": "PASS", "checks": [], "merged": False})
        check("префикс+цепь верифицируются", verify(led2) == [])
        check("n продолжается после префикса", e3["n"] == 3)
        check("генезис-обязательство = печать префикса",
              e3["prev"] == prefix_seal(read_lines(led2)[:2]))
        # правка СТАРОЙ строки префикса рвёт генезис-обязательство
        lines2 = read_lines(led2)
        d0 = json.loads(lines2[0]); d0["verdict"] = "FAIL"
        lines2[0] = json.dumps(d0, ensure_ascii=False)
        led2.write_text("\n".join(lines2) + "\n", encoding="utf-8")
        check("правка старой строки рвёт цепь",
              any("генезис" in e for e in verify(led2)))

        # 4. Перестановка сцепленных записей.
        led3 = Path(td) / "l3.jsonl"
        append_entry(led3, {"ts": "a", "repo": "r", "pr": 1, "verdict": "PASS",
                            "checks": []})
        append_entry(led3, {"ts": "b", "repo": "r", "pr": 2, "verdict": "PASS",
                            "checks": []})
        append_entry(led3, {"ts": "c", "repo": "r", "pr": 3, "verdict": "PASS",
                            "checks": []})
        l3 = read_lines(led3); l3[1], l3[2] = l3[2], l3[1]
        led3.write_text("\n".join(l3) + "\n", encoding="utf-8")
        check("перестановка поймана", verify(led3) != [])

        # 5. h без prev.
        led4 = Path(td) / "l4.jsonl"
        append_entry(led4, {"ts": "a", "repo": "r", "pr": 1, "verdict": "PASS",
                            "checks": []})
        l4 = read_lines(led4)
        d4 = json.loads(l4[0]); d5 = dict(d4); d5.pop("prev"); d5["n"] = 1
        l4.append(json.dumps(d5, ensure_ascii=False))
        led4.write_text("\n".join(l4) + "\n", encoding="utf-8")
        check("h без prev поймано", any("h без prev" in e for e in verify(led4)))

        # 6. Запись после начала цепи без печати.
        led5 = Path(td) / "l5.jsonl"
        append_entry(led5, {"ts": "a", "repo": "r", "pr": 1, "verdict": "PASS",
                            "checks": []})
        with open(led5, "a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": "x", "repo": "r", "pr": 9,
                                "verdict": "PASS", "checks": []},
                               ensure_ascii=False) + "\n")
        check("несцепленная после начала цепи поймана",
              any("после начала цепи без печати" in e for e in verify(led5)))

        # 7. Append поверх сломанного журнала запрещён.
        try:
            append_entry(led5, {"ts": "y", "repo": "r", "pr": 10,
                                "verdict": "PASS", "checks": []})
            check("append поверх разрыва запрещён", False)
        except ValueError:
            check("append поверх разрыва запрещён", True)

        # 8. Битый JSON.
        led6 = Path(td) / "l6.jsonl"
        led6.write_text("{битый\n", encoding="utf-8")
        check("битый JSON пойман", any("битый JSON" in e for e in verify(led6)))

    print("САМОТЕСТ: " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def main(argv: list) -> int:
    p = argparse.ArgumentParser(description="Журнал критерия как хеш-цепь (Ст. 5)")
    p.add_argument("--verify", nargs="?", const=str(DEFAULT_LEDGER), default=None,
                   metavar="LEDGER")
    p.add_argument("--append", metavar="ENTRY_JSON",
                   help="дописать запись (JSON-файл) в журнал")
    p.add_argument("--ledger", default=str(DEFAULT_LEDGER),
                   help="путь к журналу (по умолчанию criterion_ledger.jsonl)")
    p.add_argument("--selftest", action="store_true")
    args = p.parse_args(argv)

    if args.selftest:
        return _selftest()
    if args.append:
        entry = json.loads(Path(args.append).read_text(encoding="utf-8-sig"))
        enriched = append_entry(args.ledger, entry)
        print(json.dumps(enriched, ensure_ascii=False))
        print(f"записано сцепленно: n={enriched['n']} "
              f"h={enriched['h'][:12]}…", file=sys.stderr)
        return 0
    if args.verify is not None:
        errors = verify(args.verify)
        if errors:
            for e in errors:
                print("РАЗРЫВ:", e)
            print("ВЕРДИКТ: РАЗРЫВ/НЕСВЕРЯЕМО")
            return 1
        print("ВЕРДИКТ: ЦЕПЬ ЦЕЛА")
        return 0
    p.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
