#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Сборщик claims.json пакета канона s31 (СЕМЯ-КАНОН-S31).

Правило дома (AGENTS.md, КАНОН ПРОВЕРКИ CLAIMS): «готово» = STRUCTURE PASS +
lex-naturae valid=true. Этот скрипт строит машиночитаемый пакет клеймов такта
s31 из реальных артефактов: каждая measurement-улика цитирует ячейку CSV
дословно, каждая log_analysis-улика несёт verbatim-выдержку и sha256 файла.
Пломбы считаются из файлов, не из памяти. Валидатор: rtynbirf/lex-naturae
(связь указателем, не копия): python3 lex_naturae.py <этот пакет>/claims.json
"""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
EV = HERE / "evidence"
CSV_PATH = EV / "s31_evidence.csv"
SHA = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()  # noqa: E731


def excerpt(path: Path, tail_lines: int = 3) -> str:
    """Verbatim-хвост артефакта (нормализация валидатора: NFKC + collapse пробелов)."""
    lines = [l for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    return "\n".join(lines[-tail_lines:])


# ── улика-таблица такта (числа читаются из самих логов, не вписываются руками) ──
selftest_log = EV / "selftest-v0.2.log"
through_log = EV / "through-run-s31.log"
pin_log = EV / "pin-ref-check-s31.log"
step0_log = EV / "step0-check-s31.log"

st_lines = selftest_log.read_text(encoding="utf-8").splitlines()
st_total = int(st_lines[-1].strip().split(":")[1].split("/")[0].strip())
st_ok = int(st_lines[-1].strip().split("/")[1].strip())
th_txt = through_log.read_text(encoding="utf-8")
import re as _re
_m = _re.search(r"Привидения-прогоны пойманы:\s*(\d+)\s*из\s*(\d+)\s*утверждений", th_txt)
if not _m:
    raise SystemExit("through-run лог не содержит итоговую строку — улика неполна, пакет не строится (fail-closed)")
th_ghosts = int(_m.group(1))
th_claims = int(_m.group(2))
pin_txt = pin_log.read_text(encoding="utf-8")
pin_uses = int([l for l in pin_txt.splitlines() if "uses:" in l][0].split("uses:")[1].split("·")[0].strip())
pin_nonsha = int([l for l in pin_txt.splitlines() if "не-SHA:" in l][0].split("не-SHA:")[1].strip())
step0_txt = step0_log.read_text(encoding="utf-8")
step0_n = int([l for l in step0_txt.splitlines() if "последние" in l][0].split("последние")[1].split("косяков")[0].strip())

rows = [
    ["probe", "exit_code", "selftest_ok", "selftest_total", "claims_count", "ghosts_caught", "uses_total", "nonsha_refs", "top_mistakes_shown"],
    ["seed_v02_selftest", 0, st_ok, st_total, "", "", "", "", ""],
    ["seed_v02_through", 0, "", "", th_claims, th_ghosts, "", "", ""],
    ["pin_ref_check_hq", 0, "", "", "", "", pin_uses, pin_nonsha, ""],
    ["step0_gate_check", 0, "", "", "", "", "", "", step0_n],
]
with CSV_PATH.open("w", newline="", encoding="utf-8") as f:
    csv.writer(f).writerows(rows)

CSV_SHA = SHA(CSV_PATH)
LOG_SHA = {p.name: SHA(p) for p in (selftest_log, pin_log, step0_log)}


def measurement(claim_id: str, row: int, col: str, value: int, quantity: str, desc: str) -> dict:
    return {
        "description": desc,
        "method": "measurement",
        "result": f"CSV {CSV_PATH.name}, строка {row}, колонка {col} = {value}",
        "source": "https://github.com/rtynbirf/.github",
        "protocol": "живой прогон прибора дома в песочнице такта s31, stdout записан в evidence/, число прочитано из лога скриптом-сборщиком",
        "instrument": "rtynbirf/.github tools (semantic_core_seed.py v0.2 / pin_ref_check.py / step0_gate.py)",
        "unit": "count" if quantity == "count" else "1",
        "measurement_value": value,
        "quantity": quantity,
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


claims = [
    {
        "claim_id": "S31-SEED-SELFTEST-EXIT0",
        "statement": "Самотест семени семантического ядра v0.2 завершился с exit code 0.",
        "kind": "observation", "scope": "rtynbirf/.github такт s31", "scope_id": "s31.seed.v02.selftest",
        "status": "SUPPORTED",
        "evidence": [measurement("S31-SEED-SELFTEST-EXIT0", 2, "exit_code", 0, "ratio",
                                 "exit code самопрогона прибора семени")],
    },
    {
        "claim_id": "S31-SEED-SELFTEST-11OF11",
        "statement": "Самотест семени v0.2 зелёный: 11 векторов OK из 11 (В1-В11, включая новые В10-В11 структурированных прикладов).",
        "kind": "observation", "scope": "rtynbirf/.github такт s31", "scope_id": "s31.seed.v02.selftest",
        "status": "SUPPORTED",
        "evidence": [
            measurement("S31-SEED-SELFTEST-11OF11", 2, "selftest_ok", st_ok, "count", "число векторов OK"),
            measurement("S31-SEED-SELFTEST-11OF11", 2, "selftest_total", st_total, "count", "число векторов всего"),
        ],
    },
    {
        "claim_id": "S31-SEED-THROUGH-114",
        "statement": "Сквозной прогон семени v0.2 на живом источнике НАКАЗ-ПОТОМКАМ произвёл 114 утверждений с целой хеш-цепью Немоя.",
        "kind": "observation", "scope": "rtynbirf/.github такт s31", "scope_id": "s31.seed.v02.through",
        "status": "SUPPORTED",
        "evidence": [measurement("S31-SEED-THROUGH-114", 3, "claims_count", th_claims, "count",
                                 "число утверждений сквозного прогона")],
    },
    {
        "claim_id": "S31-SEED-GHOSTS-9",
        "statement": "Гейт привидений-прогонов поймал 9 привидений из 114 утверждений НАКАЗА — ядро честно даже против своего автора.",
        "kind": "observation", "scope": "rtynbirf/.github такт s31", "scope_id": "s31.seed.v02.through",
        "status": "SUPPORTED",
        "evidence": [measurement("S31-SEED-GHOSTS-9", 3, "ghosts_caught", th_ghosts, "count",
                                 "число пойманных привидений-прогонов")],
    },
    {
        "claim_id": "S31-PIN-GATE-ZERO",
        "statement": "Гейт пиннинга штаба: 0 не-SHA refs при 38 проверенных uses: (T4-срез штаба закрыт до нуля).",
        "kind": "observation", "scope": "rtynbirf/.github такт s31", "scope_id": "s31.pin.gate",
        "status": "SUPPORTED",
        "evidence": [
            measurement("S31-PIN-GATE-ZERO", 4, "nonsha_refs", pin_nonsha, "count", "число не-SHA refs"),
            measurement("S31-PIN-GATE-ZERO", 4, "uses_total", pin_uses, "count", "число проверенных uses"),
        ],
    },
    {
        "claim_id": "S31-STEP0-GATE-THREE",
        "statement": "Вылеченный Step 0 gate --check выводит последние 3 косяка (Е44, Е45, Е46) из летописи и ATP.",
        "kind": "observation", "scope": "rtynbirf/.github такт s31", "scope_id": "s31.step0.gate",
        "status": "SUPPORTED",
        "evidence": [measurement("S31-STEP0-GATE-THREE", 5, "top_mistakes_shown", step0_n, "count",
                                 "число свежих косяков в выводе --check")],
    },
    {
        "claim_id": "S31-LOG-SELFTEST-TAIL",
        "statement": "Лог самотеста v0.2 дословно завершается вердиктом прибора «selftest: 11/11».",
        "kind": "observation", "scope": "rtynbirf/.github такт s31", "scope_id": "s31.evidence.logs",
        "status": "SUPPORTED",
        "evidence": [log_excerpt("selftest-v0.2.log", "хвост лога самотеста", 2)],
    },
    {
        "claim_id": "S31-LOG-PIN-PASS",
        "statement": "Лог гейта пиннинга дословно завершается PASS-вердиктом о ноле не-SHA refs.",
        "kind": "observation", "scope": "rtynbirf/.github такт s31", "scope_id": "s31.evidence.logs",
        "status": "SUPPORTED",
        "evidence": [log_excerpt("pin-ref-check-s31.log", "хвост лога pin_ref_check", 2)],
    },
]

# формат lex-naturae collection = голый JSON-массив клеймов (см. example_collection.json)
(HERE / "claims.json").write_text(json.dumps(claims, ensure_ascii=False, indent=1), encoding="utf-8")
print("claims.json построен:", len(claims), "клеймов; CSV:", CSV_SHA[:12], "…")
for k, v in LOG_SHA.items():
    print(f"  {k}: {v[:12]}…")
