#!/usr/bin/env python3
"""Step 0 gate: проверяет, что агент прочитал последние косяки из реестра.

Запускается ПЕРЕД любой операцией мандата. Если агент не знает последние 3 косяка — отказ.

Usage:
    python step0_gate.py --agent <name> --mandate <id>
    python step0_gate.py --check      # просто вывести последние 3 косяка
    python step0_gate.py --selftest   # векторы против классов косяков (exit 0 зелёный)

История: К-№14 (такт s31, 2026-12-14) — гейт был слеп: пути искали
`ЛЕТОПИСЬ-ФАКТОВ.md` в `.github/docs/` и корне, а файл живёт в `docs/`; регэксп
требовал точку после номера и пропускал форматы «Е46:», «Е46 [ПОВТОР]:», табличные
`| Е20: …`; ATP Z-AI (машиночитаемый журнал агента) не читался вовсе — свежие Е43-Е46
были невидимы. Лечение: script-relative путь + широкая машина + ATP источником №2 +
дедупликация по номеру Е + selftest. Косяк записан в КОСЯКИ.md К-№14 тем же тактом.
"""
import json, re, sys, os
from pathlib import Path

# Источники косяков (по приоритету)
#   1. ЛЕТОПИСЬ-ФАКТОВ (живая, docs/ канонического штаба .github)
#   2. ATP AGENT-TRUST-PASSPORT (машиночитаемый журнал агента, docs/)
#   3. КОСЯКИ.md (операционный журнал дома, класс К) — дозаполняет до n
SOURCES_COMMENT = [
    # 1. ЛЕТОПИСЬ-ФАКТОВ (живая, docs/) — реализовано, Е47
    # 2. ATP Z-AI mistakes_recorded — реализовано, Е47
    # 3. КОСЯКИ.md (класс К) — реализовано, Е47
    # 4. 22-реестр (архивный, repo-doctrine/) — как был, не реализовано
    # 5. Worklog TH-* (H-PE11-PHOENIX/worklog.md) — как был, не реализовано
]

# Е-записи живут в начертаниях: «Е46. текст», «Е14: текст»,
# «Е22 [НОВЫЙ]: текст», «Е10 [ПОВТОР] вывода 7: текст», табличное «|  | Е20: текст |».
# Урок К-№14: (а) ^ обязан быть MULTILINE — иначе строчные записи невидимы (ловились
# только табличные через «|»); (б) буква пишется И кириллицей (Е46), И латиницей (E15);
# (в) между номером и разделителем могут стоять слова («[ПОВТОР] вывода 7:»).
_E_LINE = re.compile(r'(?:^|\|)\s*(?:[-*]\s*)?[ЕE](\d{2,3})([^:\n]*?)[:.]\s+(\S.*)', re.MULTILINE)
# К-записи: «- К-№14 · дата · тело · суть …» (заголовок строки до второго «·»)
_K_LINE = re.compile(r'^\s*[-*]?\s*[КK]-№(\d{1,3})\s*·\s*([^·]+?)\s*·\s*(\S.*)', re.MULTILINE)


def _repo_root() -> Path:
    """Корень канонического штаба: скрипт живёт в <штаб>/scripts/."""
    return Path(__file__).resolve().parent.parent


def _from_letopis(root: Path) -> list[tuple[int, str]]:
    out = []
    for p in [
        root / 'docs/ЛЕТОПИСЬ-ФАКТОВ.md',
        Path(os.environ.get('GITHUB_WORKSPACE', '.')) / '.github/docs/ЛЕТОПИСЬ-ФАКТОВ.md',
        Path('docs/ЛЕТОПИСЬ-ФАКТОВ.md'),
        Path('.github/docs/ЛЕТОПИСЬ-ФАКТОВ.md'),
        Path('ЛЕТОПИСЬ-ФАКТОВ.md'),
    ]:
        if p.exists():
            text = p.read_text(encoding='utf-8')
            for m in _E_LINE.finditer(text):
                tag = m.group(2) or ""  # verbatim-хвост до разделителя: « [ПОВТОР]», « [НОВЫЙ]»…
                out.append((int(m.group(1)), f"Е{m.group(1)}{tag}: {m.group(3).strip()[:170]}"))
            break
    return out


def _from_atp(root: Path) -> list[tuple[int, str]]:
    out = []
    for p in [
        root / 'docs/AGENT-TRUST-PASSPORT-Z-AI.json',
        Path('docs/AGENT-TRUST-PASSPORT-Z-AI.json'),
        Path(os.environ.get('GITHUB_WORKSPACE', '.')) / '.github/docs/AGENT-TRUST-PASSPORT-Z-AI.json',
    ]:
        if p.exists():
            data = json.loads(p.read_text(encoding='utf-8-sig'))  # BOM-толерантно (урок A-82)
            for mrec in data.get('mistakes_recorded', []):
                mid = str(mrec.get('id', ''))
                mm = re.match(r'[ЕE](\d{2,3})', mid)
                if not mm:
                    continue
                sess = mrec.get('session', '?')
                out.append((int(mm.group(1)), f"Е{mm.group(1)} [{sess}]: {str(mrec.get('class', ''))[:160]}"))
            break
    return out


def _from_kosyaki(root: Path) -> list[tuple[int, str]]:
    out = []
    for p in [root / 'КОСЯКИ.md', Path('КОСЯКИ.md')]:
        if p.exists():
            text = p.read_text(encoding='utf-8')
            for m in _K_LINE.finditer(text):
                body = str(m.group(3)).strip()[:150]
                out.append((0, f"К-№{m.group(1)} · {str(m.group(2)).strip()} · {body}"))
            break
    return out


def get_recent_mistakes(n=3):
    """Последние N косяков: Е-класс из летописи+ATP (дедуп по номеру, сортировка по
    номеру по возрастанию — номера растут во времени), недостаток добирается К-классом."""
    root = _repo_root()
    e_entries: dict[int, str] = {}
    for num, text in _from_letopis(root) + _from_atp(root):
        e_entries.setdefault(num, text)  # первый источник правее
    mistakes = [e_entries[k] for k in sorted(e_entries)[-n:]]
    if len(mistakes) < n:
        mistakes += [text for _num, text in _from_kosyaki(root)[- (n - len(mistakes)):]]
    return mistakes


def selftest() -> int:
    results: list[tuple[str, bool, str]] = []
    root = _repo_root()

    # В1: script-relative путь — файл найден из корня штаба при любом cwd
    let = _from_letopis(root)
    results.append(("В1 летопись найдена по пути штаба", len(let) > 0, f"записей: {len(let)}"))

    # В2: все начертания Е-записей ловятся (с точкой, с двоеточием, с [ПОВТОР], табличное,
    # кириллическое И латинское написание буквы)
    nums = {n for n, _ in let}
    results.append(("В2 двуалфавитность и начертания", {10, 11, 20, 22} <= nums,
                    f"числа: {sorted(nums)[:8]}…"))

    # В3: ATP — свежие Е43-Е46 видны
    atp = _from_atp(root)
    atp_nums = {n for n, _ in atp}
    results.append(("В3 ATP журнал читается, Е46 виден", 46 in atp_nums and len(atp) >= 40,
                    f"записей ATP: {len(atp)}, максимум: {max(atp_nums) if atp_nums else '—'}"))

    # В4: дедупликация — В ВЫХОДЕ нет повторяющихся номеров Е (источники могут
    # пересекаться: одна ошибка живёт и в летописи, и в ATP — это норма, не дубль)
    out_nums = [int(m.group(1)) for t in get_recent_mistakes(10) if (m := re.match(r'[ЕE](\d{2,3})', t))]
    results.append(("В4 выход без дублей номеров", len(out_nums) == len(set(out_nums)),
                    f"выход: {out_nums}"))

    # В5: --check отдаёт ровно 3 свежих (максимум номера Е)
    top3 = get_recent_mistakes(3)
    top3_nums = [int(m.group(1)) for t in top3 if (m := re.match(r'[ЕE](\d{2,3})', t))]
    ok = len(top3) == 3 and max({n for n, _ in (let + atp)}) in top3_nums
    results.append(("В5 последние 3 = максимум номера", ok, " · ".join(t[:40] for t in top3)))

    # В6: добор из КОСЯКИ.md при малом n=0 недоступен -> K-журнал читается отдельно
    kos = _from_kosyaki(root)
    results.append(("В6 К-журнал читается", len(kos) >= 10, f"записей К: {len(kos)}"))

    bad = 0
    for label, cond, extra in results:
        bad += 0 if cond else 1
        print(f"[{'OK ' if cond else 'FAIL'}] {label}" + (f" · {extra}" if extra else ""))
    print(f"\nselftest: {len(results) - bad}/{len(results)}")
    return 2 if bad else 0


def main():
    if '--check' in sys.argv:
        mistakes = get_recent_mistakes()
        if not mistakes:
            print("STEP0: WARNING — не найдено записей косяков. Первый запуск или источник недоступен.")
            return 0
        print(f"STEP0: последние {len(mistakes)} косяков:")
        for i, m in enumerate(mistakes, 1):
            print(f"  {i}. {m[:120]}...")
        print("\nSTEP0: прочитай их. Не повторяй. Затем — продолжай.")
        return 0

    if '--selftest' in sys.argv:
        sys.exit(selftest())

    # Gate mode: agent must acknowledge
    agent = ''
    mandate = ''
    for i, a in enumerate(sys.argv):
        if a == '--agent' and i+1 < len(sys.argv): agent = sys.argv[i+1]
        if a == '--mandate' and i+1 < len(sys.argv): mandate = sys.argv[i+1]

    mistakes = get_recent_mistakes()
    if not mistakes:
        print("STEP0: PASS (нет записей косяков — первый запуск)")
        return 0

    print(f"STEP0: AGENT={agent} MANDATE={mandate}")
    print(f"STEP0: Прочитай последние {len(mistakes)} косяков перед операцией:")
    for i, m in enumerate(mistakes, 1):
        print(f"  {i}. {m[:120]}...")
    print()
    print("STEP0: Подтверди (введи 'read' если прочитал):")
    # In CI mode, auto-pass with --ci flag
    if '--ci' in sys.argv:
        print("STEP0: PASS (CI mode — auto)")
        return 0
    # Interactive
    try:
        resp = input().strip().lower()
        if resp == 'read':
            print("STEP0: PASS")
            return 0
        else:
            print("STEP0: FAIL — агент не подтвердил чтение")
            return 1
    except EOFError:
        print("STEP0: PASS (non-interactive)")
        return 0

if __name__ == '__main__':
    sys.exit(main())
