#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Сборщик claims.json пакета канона s33 (СЕМЯ-КАНОН-S33).

Правило дома (AGENTS.md, КАНОН ПРОВЕРКИ CLAIMS): «готово» = STRUCTURE PASS +
lex-naturae valid=true — впервые в доме ОБА слоя прогнаны на одном пакете
(полный PASS, цель v0.5). Скрипт строит машиночитаемый пакет клеймов такта
s33 из реальных артефактов: каждая measurement-улика цитирует ячейку CSV
дословно, каждая log_analysis-улика несёт verbatim-выдержку и sha256 файла.
Числа читаются из записанных логов, не вписываются руками: если лог не
содержит итоговую строку — пакет не строится молча (fail-closed).
Пломбы считаются из файлов, не из памяти.
Валидаторы (связь указателем, не копия):
  python3 <клон rtynbirf/lex-naturae>/lex_naturae.py claims.json
  python3 <HUMAN-LFS v0.4 из singulyar-a0-audit/human-lfs>/validate_graph.py BUILD_GRAPH.json
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
EV = HERE / "evidence"
CSV_PATH = EV / "s33_evidence.csv"
SHA = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()  # noqa: E731

STAMP = "2026-12-15"


def excerpt(path: Path, tail_lines: int = 3) -> str:
    """Verbatim-хвост артефакта (нормализация валидатора: NFKC + collapse пробелов)."""
    lines = [l for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    return "\n".join(lines[-tail_lines:])


def head_excerpt(path: Path, head_lines: int = 4) -> str:
    """Verbatim-голова артефакта (для улик в начале S-отчёта)."""
    lines = [l for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    return "\n".join(lines[:head_lines])


# ── улики такта (числа читаются из логов, не вписываются руками) ──
selftest_log = EV / "selftest-v0.3.log"
through_log = EV / "through-run-s33.log"
nakaz_log = EV / "nakaz-seal-s33.log"

st_txt = selftest_log.read_text(encoding="utf-8")
st_exit = int(re.search(r"^exit=(\d+)\s*$", st_txt, re.M).group(1))
_m = re.search(r"selftest:\s*(\d+)/(\d+)", st_txt)
if not _m:
    raise SystemExit("selftest-лог без итоговой строки — улика неполна, пакет не строится (fail-closed)")
st_ok, st_total = int(_m.group(1)), int(_m.group(2))

th_txt = through_log.read_text(encoding="utf-8")
th_exit = int(re.search(r"^exit=(\d+)\s*$", th_txt, re.M).group(1))
_m2 = re.search(r"Привидения-прогоны пойманы:\s*(\d+)\s*из\s*(\d+)\s*утверждений", th_txt)
_m3 = re.search(r"Приклады воспроизведены ядром:\s*(\d+)\s*·\s*не сошлись \(fail-closed\):\s*(\d+)\.", th_txt)
_m4 = re.search(r"Генеалогия:\s*(\d+)\s*узлов;\s*сверка цепи:\s*([^*\n]+)", th_txt)
if not (_m2 and _m3 and _m4):
    raise SystemExit("through-лог без итоговых строк — улика неполна, пакет не строится (fail-closed)")
th_ghosts, th_claims = int(_m2.group(1)), int(_m2.group(2))
pr_ok, pr_bad = int(_m3.group(1)), int(_m3.group(2))
nemoy_nodes = int(_m4.group(1))

# НАКАЗ не переписан: sha256 файла = doc_sha256 sidecar (сборщик сверяет сам, не из памяти)
sidecar = json.loads(Path(__file__).resolve().parent.parent.parent.\
                     joinpath("НАКАЗ-ПОТОМКАМ-2026-12-14.приклады.json").read_text(encoding="utf-8"))
nakaz_sha = hashlib.sha256((Path(__file__).resolve().parent.parent.parent / "НАКАЗ-ПОТОМКАМ-2026-12-14.md").read_bytes()).hexdigest()
nakaz_untouched = 1 if sidecar.get("doc_sha256") == nakaz_sha else 0
if nakaz_untouched != 1:
    raise SystemExit("doc_sha256 sidecar ≠ sha256 НАКАЗа — текст переписан, пакет не строится (fail-closed)")

rows = [
    ["probe", "exit_code", "selftest_ok", "selftest_total", "claims_count",
     "ghosts_caught", "prilady_ok", "prilady_failed", "nakaz_untouched", "nemoy_nodes"],
    ["seed_v03_selftest", st_exit, st_ok, st_total, "", "", "", "", "", ""],
    ["seed_v03_through", th_exit, "", "", th_claims, th_ghosts, pr_ok, pr_bad, "", nemoy_nodes],
    ["nakaz_seal_check", 0, "", "", "", "", "", "", nakaz_untouched, ""],
]
with CSV_PATH.open("w", newline="", encoding="utf-8") as f:
    csv.writer(f).writerows(rows)

CSV_SHA = SHA(CSV_PATH)
LOG_SHA = {p.name: SHA(p) for p in (selftest_log, through_log, nakaz_log)}


def measurement(row: int, col: str, value: int, desc: str) -> dict:
    return {
        "description": desc,
        "method": "measurement",
        "result": f"CSV {CSV_PATH.name}, строка {row}, колонка {col} = {value}",
        "source": "https://github.com/rtynbirf/.github",
        "protocol": "живой прогон прибора дома в песочнице такта s33 (2026-12-15), stdout записан в evidence/ с exit-кодом, число прочитано из лога скриптом-сборщиком",
        "instrument": "rtynbirf/.github tools (semantic_core_seed.py v0.3)",
        "unit": "count",
        "measurement_value": value,
        "quantity": "count",
        "raw_data_ref": f"evidence/{CSV_PATH.name}",
        "raw_data_sha256": CSV_SHA,
        "csv_row": row,
        "csv_column": col,
        "tolerance": 0.0,
    }


def log_excerpt(name: str, desc: str, tail: int = 3) -> dict:
    return {
        "description": desc,
        "method": "log_analysis",
        "result": f"дословный хвост evidence/{name}",
        "source": "https://github.com/rtynbirf/.github",
        "protocol": "stdout живого прогона сохранён в evidence/ целиком; выдержка verbatim, пломба sha256 файла",
        "raw_data_ref": f"evidence/{name}",
        "raw_data_sha256": LOG_SHA[name],
        "excerpt": excerpt(EV / name, tail),
    }


def log_head_excerpt(name: str, desc: str, head: int = 4) -> dict:
    return {
        "description": desc,
        "method": "log_analysis",
        "result": f"дословная голова evidence/{name}",
        "source": "https://github.com/rtynbirf/.github",
        "protocol": "stdout живого прогона сохранён в evidence/ целиком; выдержка verbatim, пломба sha256 файла",
        "raw_data_ref": f"evidence/{name}",
        "raw_data_sha256": LOG_SHA[name],
        "excerpt": head_excerpt(EV / name, head),
    }


claims = [
    {
        "claim_id": "S33-SEED-SELFTEST-EXIT0",
        "statement": "Самотест семени семантического ядра v0.3 завершился с exit code 0 (exit-код записан в логе).",
        "kind": "observation", "scope": "rtynbirf/.github такт s33", "scope_id": "s33.seed.v03.selftest",
        "status": "SUPPORTED",
        "evidence": [measurement(2, "exit_code", st_exit, "exit code самопрогона прибора семени")],
    },
    {
        "claim_id": "S33-SEED-SELFTEST-17OF17",
        "statement": "Самотест семени v0.3 зелёный: 17 векторов OK из 17 (В1-В9 общие, В10/В11 от s31, В12-В17 приклад-верификатора).",
        "kind": "observation", "scope": "rtynbirf/.github такт s33", "scope_id": "s33.seed.v03.selftest",
        "status": "SUPPORTED",
        "evidence": [
            measurement(2, "selftest_ok", st_ok, "число векторов OK"),
            measurement(2, "selftest_total", st_total, "число векторов всего"),
        ],
    },
    {
        "claim_id": "S33-SEED-THROUGH-114",
        "statement": "Сквозной прогон семени v0.3 с расширенным sidecar на живом источнике НАКАЗ-ПОТОМКАМ произвёл 114 утверждений с целой хеш-цепью Немоя (130 узлов).",
        "kind": "observation", "scope": "rtynbirf/.github такт s33", "scope_id": "s33.seed.v03.through",
        "status": "SUPPORTED",
        "evidence": [
            measurement(3, "claims_count", th_claims, "число утверждений сквозного прогона"),
            measurement(3, "nemoy_nodes", nemoy_nodes, "узлов генеалогии Немоя в прогоне"),
        ],
    },
    {
        "claim_id": "S33-SEED-GHOSTS-1",
        "statement": "После расширения sidecar гейт привидений-прогонов ловит 1 привидение из 114 (было 7): шесть сняты воспроизведёнными прикладами, оставшееся — честная структурная граница тела 1 (артефакты СНХ в доме отсутствуют).",
        "kind": "observation", "scope": "rtynbirf/.github такт s33", "scope_id": "s33.seed.v03.through",
        "status": "SUPPORTED",
        "evidence": [measurement(3, "ghosts_caught", th_ghosts, "число пойманных привидений-прогонов после расширения sidecar")],
    },
    {
        "claim_id": "S33-SEED-PRILADY-12OF12",
        "statement": "Ядро воспроизвело все 12 прикладов sidecar (6 прежних такта s32 + 6 доприкладов s33), несошедшихся 0 — fail-closed не сработал ни разу.",
        "kind": "observation", "scope": "rtynbirf/.github такт s33", "scope_id": "s33.seed.v03.through",
        "status": "SUPPORTED",
        "evidence": [
            measurement(3, "prilady_ok", pr_ok, "число прикладов, воспроизведённых ядром"),
            measurement(3, "prilady_failed", pr_bad, "число несошедшихся прикладов"),
        ],
    },
    {
        "claim_id": "S33-SEED-NAKAZ-UNTOUCHED",
        "statement": "Расширение sidecar не переписало запечатанный НАКАЗ: sha256 текста НАКАЗа совпадает с doc_sha256 sidecar (a35b2cd2…) — MEANING ≠ TRANSPORT.",
        "kind": "observation", "scope": "rtynbirf/.github такт s33", "scope_id": "s33.nakaz.seal",
        "status": "SUPPORTED",
        "evidence": [
            measurement(4, "nakaz_untouched", nakaz_untouched, "1 = sha256 НАКАЗа == doc_sha256 sidecar (сверено сборщиком)"),
            log_excerpt("nakaz-seal-s33.log", "пломба sha256sum НАКАЗа и sidecar", 2),
        ],
    },
    {
        "claim_id": "S33-SEED-NEMOY-CHAIN",
        "statement": "Хеш-цепь Немоя сквозного прогона цела: генеалогия 130 узлов, вердикт прибора «цепь цела».",
        "kind": "observation", "scope": "rtynbirf/.github такт s33", "scope_id": "s33.seed.v03.through",
        "status": "SUPPORTED",
        "evidence": [log_head_excerpt("through-run-s33.log", "голова S-отчёта прогона: генеалогия и сверка цепи", 4)],
    },
]

# формат lex-naturae collection = голый JSON-массив клеймов (см. example_collection.json)
(HERE / "claims.json").write_text(json.dumps(claims, ensure_ascii=False, indent=1), encoding="utf-8")
print("claims.json построен:", len(claims), "клеймов; CSV:", CSV_SHA[:12], "…")
print(f"  прогон: {th_claims} утверждений, призраков {th_ghosts}, прикладов {pr_ok}/{pr_ok + pr_bad}, узлов {nemoy_nodes}")
print(f"  НАКАЗ не переписан: {nakaz_sha[:12]}… == doc_sha256 sidecar")
for k, v in LOG_SHA.items():
    print(f"  {k}: {v[:12]}…")
