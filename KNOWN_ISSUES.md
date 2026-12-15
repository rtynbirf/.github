# KNOWN ISSUES · .github — известные красные и шрамы

> Срез **2026-12-01 18:51 UTC (R-1201-B)**. Полный append-only журнал: docs/КАРТА-ОРГАНИЗМА-2026-12-01.md → раздел 5 (К-1…К-38).

## Живые красные на срезе
- CodeQL failure ×5 тел (autobuild в «Analyze (Python)»; единый шаблон) — .github, khozyain, repo-doctrine, free-man, hologram → ТЗ-14
- disciplina-myshleniya «дисциплина» ×4 красных за день → ТЗ-8
- meta «meta-drift» failure 15:32 → ТЗ-8
- lex-domus «zhurnal-takt» failure (11-30, пропущен R-1201-A) — К-36
- universal-agent «Push on main» (архив) — К-23 · **ЗАКРЫТ 2026-12-15**: тело распаковано решением владельца, Actions включены, красный устранён (ruff E401/E702/E741 + пересборка манифеста T17), CI 4/4 SUCCESS на ec0df6a (CodeQL run 49515657749 SUCCESS; детали — polimat-hub R-021/срез 11)
- rtynbirf «Доктор гейтов» cancelled 15:42 — прогон поглощён; на новом sha проверить

## Закрыто в этом раунде
- 17 runs action_required одобрены (lfs-core ×10, karta ×4, lex-naturae ×3) — К-35
- pages-cancelled ×8 — доброкачественно: latest build = built на HEAD всех тел
- assembly-protocol «pasichnik» — зелёный на срезе 18:51

## Известные квирки
- GitHub Release вычищает кириллицу из имён активов (К-12) — ASCII-имена
- urllib с 'Method: DELETE' не выполняет DELETE (К-13) — u.Request(method=)
- имя тега, побывавшее у иммутабельного релиза, не создаётся повторно (agryp: v1.0/v1.1/kit-round-12 выжжены)
