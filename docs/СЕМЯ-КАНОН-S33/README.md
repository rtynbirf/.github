# СЕМЯ-КАНОН-S33 · полный канон такта s33: приклады на призраков + ОБА слоя канона

Пакет по канону AGENTS.md «КАНОН ПРОВЕРКИ CLAIMS»: «готово» = **STRUCTURE PASS +
lex-naturae valid=true**. Это **первый полный PASS в доме** — оба слоя канона
прогнаны на одном пакете (до этого канон шёл одним слоем; «Референса полного
PASS пока нет — это цель v0.5», docs/КАНОН-ПРОВЕРКИ-CLAIMS.md).

Связь указателем (не копия): валидаторы живут в своих канонических носителях —
[rtynbirf/lex-naturae](https://github.com/rtynbirf/lex-naturae) (`lex_naturae.py`) и
[rtynbirf/singulyar-a0-audit](https://github.com/rtynbirf/singulyar-a0-audit)
(`human-lfs/HUMAN_LFS_v0_4.zip` → `validate_graph.py`).

## Что канонизируется (такт s33, 2026-12-15)

1. **Расширение sidecar `prilady.v1` на призраков**: 6 прикладов (s32) → 12 — шесть
   доприкладов на строки-призраки НАКАЗа (такт 5, счёт компендиума, сравнение с v6,
   вердикт §4, изоморфизм 1, завет 3). Текст запечатанного НАКАЗа не переписан:
   sha256 `a35b2cd2…` = `doc_sha256` sidecar (MEANING ≠ TRANSPORT).
2. **Сквозной прогон v0.3 с расширенным sidecar**: 114 утверждений, приклады
   **12/12 воспроизведены ядром, 0 несошедшихся**, призраков **1 (было 7)**,
   130 узлов Немоя, цепь цела, exit 0. Самотест 17/17, exit 0.
3. **Честная граница**: оставшийся призрак — строка «Тело 1 — ПАНКОДЕКС (СНХ)»:
   артефактов тела 1 в доме нет (§7 КАРТЫ НАКАЗа: «в дом не перенесено»), приклад
   невозможен без переноса тела — узел `s33_ghost_boundary_body1` статус **UNKNOWN**
   прямо в графе (exit_criteria: «Unknowns and unverified claims remain visible»).

## Как проверить (2 команды валидаторов + пересборка)

```
python3 docs/СЕМЯ-КАНОН-S33/build_claims.py                          # пересобрать CSV + claims.json из улик
python3 <HUMAN-LFS v0.4>/validate_graph.py docs/СЕМЯ-КАНОН-S33/BUILD_GRAPH.json   # → STRUCTURE: PASS · LOCK: ok
python3 <клон lex-naturae>/lex_naturae.py docs/СЕМЯ-КАНОН-S33/claims.json         # → "valid": true, 7 SUPPORTED
```

Одной командой: `bash docs/СЕМЯ-КАНОН-S33/run_check.sh <validate_graph.py> <lex_naturae.py>`
(пересборка + оба слоя; exit 1 у lex_naturae = только single-evidence предупреждения).

Ожидаемо: `STRUCTURE: PASS (5 nodes) · CLAIMS: PASS=4, FAIL=0, PARTIAL=0, UNKNOWN=1 · LOCK: ok`
и `"valid": true, 7 клеймов SUPPORTED, graph_errors: []`.

## Что в пакете

| Файл | Что это |
|---|---|
| `BUILD_GRAPH.json` | структурный слой (HUMAN-LFS v0.4): 5 узлов — 2 прогона прибора, sidecar-транспорт, честная граница (UNKNOWN), прогон содержания |
| `BUILD_GRAPH.lock.json` | хеш каждого узла; потеря/тихая правка узла = ошибка валидатора |
| `claims.json` | содержательный слой (lex-naturae): 7 клеймов такта s33; строится `build_claims.py`, не правится руками |
| `build_claims.py` | сборщик: числа читаются из логов, пломбы считаются из файлов; расхождение = отказ сборки (fail-closed) |
| `run_check.sh` | полный канон одной командой: пересборка + STRUCTURE + lex-naturae |
| `evidence/s33_evidence.csv` | числовая таблица прогонов; ячейки цитируются клеймами дословно |
| `evidence/selftest-v0.3.log` | stdout `--selftest` (17/17), exit-код записан в логе |
| `evidence/through-run-s33.log` | stdout сквозного прогона с sidecar (114/1/12/130/цепь цела), exit-код записан в логе |
| `evidence/nakaz-seal-s33.log` | sha256sum НАКАЗа и sidecar (текст не переписан) |
| `evidence/lexnaturae-s33.log` | stdout lex_naturae.py на claims.json: `"valid": true` |
| `evidence/structure-s33.log` | stdout validate_graph.py: `STRUCTURE: PASS`, LOCK записан |

## Честные границы

- Улики сняты в песочнице такта; «свидетель — не автор»: независимый перепрогон —
  тремя командами выше из чистого клона.
- **Lock self-attestation** (граница канона): правка и графа, и lock одновременно
  валидатор не ловит — внешний witness нужен для полного доверия.
- **Excerpt cherry-pick**: цитаты verbatim, но контекст может быть отрицанием —
  класс Г-ghost гейтит это в ядре, semantic gap остаётся границей канона.
- exit-коды прогонов записаны в самих логах (`exit=0` хвостом) — число в CSV
  прочитано сборщиком из лога, не вписано руками.
- 10 предупреждений single-evidence — не блокирующие (класс A-149).
- Валидаторы не fetching'ают URL и не проверяют истинность содержания — только
  структуру и дословность; истину подтверждает независимый перепрогон.
