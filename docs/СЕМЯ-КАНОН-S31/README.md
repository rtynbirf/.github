# СЕМЯ-КАНОН-S31 · пакет проверки клеймов такта 2026-12-14 (исполнитель Z.ai s31)

Пакет по канону AGENTS.md «КАНОН ПРОВЕРКИ CLAIMS»: «готово» = STRUCTURE PASS +
lex-naturae valid=true. Связь указателем (не копия): валидатор живёт в
[rtynbirf/lex-naturae](https://github.com/rtynbirf/lex-naturae) — `lex_naturae.py`.

## Как проверить (2 команды из клона штаба)

```
python3 docs/СЕМЯ-КАНОН-S31/build_claims.py            # пересобрать claims.json из улик
python3 <клон lex-naturae>/lex_naturae.py docs/СЕМЯ-КАНОН-S31/claims.json
```

Ожидаемо: `"valid": true`, 8 клеймов SUPPORTED, проверки `csv_cell_value` +
`text_excerpt` против локальных артефактов; exit_code 1 = только single-evidence
предупреждения (не блокирующие, класс A-149).

## Что в пакете

| Файл | Что это |
|---|---|
| `claims.json` | 8 клеймов такта s31 (строится `build_claims.py`, не правится руками) |
| `evidence/s31_evidence.csv` | числовая таблица прогонов; ячейки цитируются клеймами дословно |
| `evidence/selftest-v0.2.log` | stdout `semantic_core_seed.py --selftest` (11/11, exit 0) |
| `evidence/through-run-s31.log` | хвост stdout сквозного прогона v0.2 на НАКАЗ-ПОТОМКАМ |
| `evidence/pin-ref-check-s31.log` | stdout гейта пиннинга штаба (38 uses, 0 не-SHA) |
| `evidence/step0-check-s31.log` | stdout леченого Step 0 gate (Е44/Е45/Е46 из любого cwd) |

## Честные границы

- Улики сняты в песочнице такта; «свидетель — не автор»: независимый перепрогон
  любой желающий делает двумя командами выше.
- Пломбы пересчитываются сборщиком из файлов при каждой сборке; расхождение
  sha256 = файл подменён, пакет не собирается молча.
- Канон BUILD_GRAPH STRUCTURE (HUMAN-LFS) на клеймы такта не натянут — следующий
  такт по полномочиям органов (граница перенята у СЕМЯ-отчёта §6).
