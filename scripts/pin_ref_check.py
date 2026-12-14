#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pin_ref_check · T4 п.3 (ДОРОЖНАЯ-КАРТА): гейт пиннинга экшенов SHA-пломбами.

Падает (exit 1) на любом `uses:` с не-SHA рефом, кроме легальных исключений:
  - `./...`            — локальные reusable workflow (пиннить нечем — это файл репо);
  - `docker://...`     — образы Docker (пиннинг — дайджестом, отдельный механизм).
Inline-комментарий после рефа — легален («uses: actions/checkout@SHA # v4»):
реф читается до первого whitespace/# (урок Е44 такта s31: комментарий — не реф,
иначе чекер объявляет 35 ложных дыр на запинненном флоте).

Usage:
  python scripts/pin_ref_check.py                 # скан штаба (оба каталога workflow)
  python scripts/pin_ref_check.py --root <dir>    # скан чужого тела (флот)
  python scripts/pin_ref_check.py --selftest      # векторы против классов косяков
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

USES = re.compile(r'uses:\s*([^\s#\'"]+)')
SHA40 = re.compile(r'[0-9a-f]{40}')
_DIRS = ('.github/workflows', 'workflows')

LEGAL_PREFIXES = ('docker://', './')


def scan(root: Path) -> tuple[list[str], int]:
    bad: list[str] = []
    total = 0
    found = []
    for d in _DIRS:
        found += sorted((root / d).glob('*.yml'))
        found += sorted((root / d).glob('*.yaml'))
    for p in found:
        for i, line in enumerate(p.read_text(encoding='utf-8').splitlines(), 1):
            m = USES.search(line)
            if not m:
                continue
            total += 1
            ref = m.group(1).strip()
            if ref.startswith(LEGAL_PREFIXES):
                continue
            tail = ref.rsplit('@', 1)
            if len(tail) != 2 or not SHA40.fullmatch(tail[1]):
                bad.append(f'{p.relative_to(root)}:{i}: {ref}')
    return bad, total


def selftest() -> int:
    results: list[tuple[str, bool, str]] = []
    tmp = Path('/tmp') / 'pin_ref_check_selftest'
    # урок такта s31: самотест с памятью среды лжёт на повторном прогоне —
    # векторы обязаны стартовать из чистого каталога, а не из хвостов прошлого прогона
    import shutil
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True, exist_ok=True)
    wf = tmp / '.github' / 'workflows'
    wf.mkdir(parents=True, exist_ok=True)
    sha = 'a' * 40

    # П1: запинненный с inline-комментарием — легален (Е44)
    (wf / 'a.yml').write_text(
        'steps:\n  - uses: actions/checkout@' + sha + ' # v4 · SHA резолвнут живым GET\n',
        encoding='utf-8')
    bad, total = scan(tmp)
    results.append(('П1 SHA с комментарием легален', len(bad) == 0 and total == 1, str(bad)))

    # П2: тег — дыра
    (wf / 'b.yml').write_text('steps:\n  - uses: actions/checkout@v4\n', encoding='utf-8')
    bad, total = scan(tmp)
    results.append(('П2 тег ловится', len(bad) == 1 and 'b.yml:2' in bad[0], str(bad)))

    # П3: локальный reusable и docker:// — легальны
    (wf / 'c.yml').write_text(
        'jobs:\n  x:\n    uses: ./.github/workflows/a.yml\n'
        '  y:\n    image: docker://alpine:3\n    uses: docker://alpine:3\n', encoding='utf-8')
    bad, total = scan(tmp)
    results.append(('П3 ./ и docker:// легальны', len(bad) == 1 and 'b.yml' in bad[0], str(bad)))

    # П4: @main у reusable workflow — дыра (то, что нашли в штабе 2026-12-14)
    (wf / 'd.yml').write_text('jobs:\n  w:\n    uses: org/repo/.github/workflows/x.yml@main\n',
                              encoding='utf-8')
    bad, _ = scan(tmp)
    results.append(('П4 reusable @main ловится', len(bad) == 2 and any('d.yml' in b for b in bad),
                    str(bad)))

    bad_count = sum(0 if cond else 1 for _l, cond, _e in results)
    for label, cond, extra in results:
        print(f"[{'OK ' if cond else 'FAIL'}] {label}" + (f" · {extra}" if extra else ""))
    print(f"\nselftest: {len(results) - bad_count}/{len(results)}")
    return 2 if bad_count else 0


def main() -> int:
    if '--selftest' in sys.argv:
        sys.exit(selftest())
    root = Path(sys.argv[sys.argv.index('--root') + 1]) if '--root' in sys.argv else Path(__file__).resolve().parent.parent
    bad, total = scan(root)
    print(f'pin_ref_check: {root.name} · uses: {total} · не-SHA: {len(bad)}')
    for b in bad:
        print(f'  ДЫРА {b}')
    if bad:
        print('FAIL: гейт пиннинга поймал не-SHA реф (T4). Пинни живым GET /repos/{owner}/{repo}/commits/{ref}.')
        return 1
    print('PASS: все uses: локальны, docker:// или SHA-пломбы.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
