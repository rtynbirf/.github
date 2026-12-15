#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
СЕМЯ СЕМАНТИЧЕСКОГО ЯДРА (P0) — исполняемое зерно D/U/R/P/A/N/S · v0.3 · 2026-12-14

Мандат дома (AGENTS.md, ОБЩИЙ МАНДАТ ОРГАНИЗМА): организм rtynbirf, «в центре которого —
семантическое ядро письменного текста». P0 = реальная сквозная работа ядра. Это семя —
первый исполняемый сквозной такт: текст проходит R→P→D→U→A→N→S, каждый этап пишет узел
генеалогии (N — Немой, append-only хеш-цепь), финальный отчёт читает человек (S).

v0.2 (такт s31, второй исполнитель на origin) — СТРУКТУРИРОВАННЫЕ ПРИКЛАДЫ (честный хвост
  отчёта v0.1 §3.2): сквозной прогон пишет claims.json — каждое утверждение несёт приклад
  в машиночитаемых полях (exit_code, stdout_sha256, источник+sha, пломба узла D в Немое).
  «Приклад снимает призрака» теперь работает не только внутри прогона (В3), но и
  ПЕРЕДАЁТСЯ наружу: любой инструмент дома читает поля, а не пересказ.

v0.3 (такт s32, вливание двух параллельных исполнителей — G-2 в жизни дома): ПРИКЛАД-
  ВЕРИФИКАТОР (правило 48 в обе стороны). Приклад клейма не принимается на веру — ядро
  само воспроизводит его (file_sha256 / file_contains / file_exists / cmd) и только при
  сходстве поднимает статус в OBSERVED с пометой «приклад воспроизведён ядром».
  Несошедшийся приклад — не ложь и не призрак: UNKNOWN + причина (fail-closed,
  противоречие сохраняется в генеалогии). Приклады подаются машиночитаемым sidecar-файлом
  (schema prilady.v1, --claims): каждый — якорем-подстрокой к строке-утверждению
  запечатанного документа. Текст запечатанного документа не переписывается:
  MEANING ≠ TRANSPORT, sidecar — транспорт прикладов. Страж пути: только относительные
  пути внутри корня клона — чужой sidecar не увидит ядром за пределы дома.

СЕМЬ БУКВ (по мандату аккаунта rtynbirf):
  R — RUVSON: корпус источников с provenance (путь + sha256 + verbatim-фрагмент).
  P — Processors: преобразование текста в утверждения; каждый акт — узел генеалогии.
  D — Discipline of Thinking: суд утверждения. Связь указателем (не копия):
      канонический КВ-ФСМ дома ДОМ/claim_verifier_fsm.py (v2.1) выносит вердикт,
      а над ним работает ГЕЙТ ПРИВИДЕНИЙ-ПРОГОНОВ (класс Г-ghost, этот файл).
  U — USE: исполнительный механизм. Исполняется только инструкция со спекой;
      exit code и sha256 stdout записываются как приклад.
  A — Assessors: оценка — СИГНАЛ, НЕ ДОКАЗАТЕЛЬСТВО: score не повышает статус.
  N — Nemoy: append-only генеалогия (JSONL, хеш-цепь prev=sha256).
  S — Singulyar: человекочитаемый отчёт. MEANING ≠ TRANSPORT: транспорт-факт
      (байты/exit code) пишется как приклад, смысл — как статус, не подменяя друг друга.

ГЕЙТ ПРИВИДЕНИЙ-ПРОГОНОВ (класс Г-ghost, правило дома 48 «КЛЕЙМ НЕСЁТ АРТЕФАТ»):
  утверждение о выполнении («прогон прошёл», «тесты зелёные», «готово», «ВЕРИФИЦИРОВАНО»…)
  без приклада (exit_code / run_id / sha256 артефакта / sha256 лога) — ПРИВИДЕНИЕ:
  вердикт КВ-ФСМ сохраняется в генеалогии (противоречие не выбрасывается), но статус
  принуждается в UNKNOWN + тег ghost_run. UNKNOWN ≠ FALSE: призрак — не ложь, а
  неопределённость до приклада.

Мост вердиктов КВ-ФСМ в маркеры честности дома (детерминированный, никакой магии):
  ACCEPT_FACT   + приклад  -> OBSERVED
  ACCEPT_FACT   без приклада -> UNKNOWN  (правило 48: без артефакта не факт)
  ACCEPT_INFERRED          -> INFERRED
  ACCEPT_AS_REPORT         -> UNKNOWN  (пересказ чужого — не наше наблюдение)
  ACCEPT_SPEC              -> PROPOSED (спецификация = предложение к исполнению)
  FLAG_* / HOLD_* / призрак -> UNKNOWN (+ тег причины)

Запуск:
  python3 tools/semantic_core_seed.py --selftest            (exit 0 зелёный, 2 красный)
  python3 tools/semantic_core_seed.py --through-run --out <dir> [--source <файл>] [--claims <json>]
                                                            (сквозной прогон: S-отчёт + nemoy.jsonl + claims.json + verdicts.csv)
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True  # не сорить __pycache__ (Ф1 закон клининга)

# --- связь указателем на канон дома (не копия): КВ-ФСМ v2.1 -------------------
try:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ДОМ"))
    from claim_verifier_fsm import Claim, VerifierFSM  # noqa: E402
except ImportError:
    print("СЕМЯ ЖИВЁТ В РЕПО: рядом нужен ДОМ/claim_verifier_fsm.py (связь указателем, не копией). "
          "Запусти из клона rtynbirf/.github. exit 3 (fail-closed, не подделка).", file=sys.stderr)
    sys.exit(3)

STAGES = ("R", "P", "D", "U", "A", "N", "S")
STATUSES = ("OBSERVED", "INFERRED", "PROPOSED", "UNKNOWN")

# --- класс Г-ghost: детектор привидений-прогонов (детерминированный) ----------
_GHOST_RE = re.compile(
    r"\b(прогон\w*\s+(прош\w*|зелён\w*|ок)\b|прогнан\w*|запущен\w*|"
    r"тест\w*\s+(прошл\w*|пройден\w*|зелён\w*)|"
    r"готово|сделано|закрыто|результат\s+положительн\w+|PASS|VERIFIED|"
    r"ВЕРИФИЦИРОВАНО|GREEN|ALL\s+OK)\b", re.IGNORECASE)

ARTIFACT_KEYS = ("exit_code", "run_id", "artifact_sha256", "raw_sha256", "log_sha256")

# --- приклад-верификатор (v0.3): ядро воспроизводит приклад само ---------------
PRILAD_KINDS = ("file_sha256", "file_contains", "file_exists", "cmd")


def verify_artifact(art: dict, root: Path) -> tuple[bool, str, dict]:
    """Воспроизведение приклада ядром. Возврат (сошёлся?, причина, честные поля приклада).

    Страж пути: только относительные пути внутри корня клона, без «..» —
    чужой sidecar не может увести ядро за пределы дома. Fail-closed:
    любой сбой — (False, причина, {}), никакого traceback-подделывания.
    """
    kind = art.get("kind")
    path = art.get("path")
    try:
        target = None
        if kind != "cmd":
            if not path or Path(path).is_absolute() or ".." in Path(path).parts:
                return False, "путь вне корня клона (страж)", {}
            target = root / path
        if kind == "file_sha256":
            real = hashlib.sha256(target.read_bytes()).hexdigest()
            ok = real == art.get("sha256")
            return (ok, "" if ok else f"sha256 не сошёлся: ждано {str(art.get('sha256'))[:12]}…, есть {real[:12]}…",
                    {"artifact_sha256": real})
        if kind == "file_contains":
            needle = art.get("needle", "")
            raw = target.read_bytes()
            ok = needle.encode("utf-8") in raw
            return (ok, "" if ok else f"игла не найдена в {path}",
                    {"artifact_sha256": hashlib.sha256(raw).hexdigest()})
        if kind == "file_exists":
            ok = target.exists()
            return (ok, "" if ok else f"файла нет: {path}",
                    {"run_id": f"file_exists:{path}"})
        if kind == "cmd":
            proc = subprocess.run(art.get("cmd", []), capture_output=True, text=True, timeout=60, cwd=root)
            out_sha = hashlib.sha256(proc.stdout.encode()).hexdigest()
            ok = proc.returncode == art.get("exit_code") and (not art.get("stdout_sha256") or out_sha == art["stdout_sha256"])
            why = "" if ok else f"исполнение не сошлось: exit {proc.returncode} (ждано {art.get('exit_code')})"
            return (ok, why, {"exit_code": proc.returncode, "stdout_sha256": out_sha})
        return False, f"неизвестный род приклада: {kind} (жанно {', '.join(PRILAD_KINDS)})", {}
    except Exception as exc:  # fail-closed: сбой воспроизведения — причина, не трейсбек
        return False, f"приклад не воспроизведён: {type(exc).__name__}: {exc}", {}


def load_sidecar(path: Path) -> dict:
    """Sidecar прикладов (schema prilady.v1). Чужая схема — ValueError (fail-closed)."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("schema") != "prilady.v1":
        raise ValueError(f"схема sidecar не prilady.v1: {data.get('schema')!r}")
    if not isinstance(data.get("claims"), list):
        raise ValueError("claims не список — fail-closed")
    return data


def merge_sidecar(claims: list[dict], sidecar: dict) -> list[dict]:
    """Прикрепление прикладов к утверждениям по якорю-подстроке (первый подходящий якорь).

    Е48: якорь обязан быть ДОСЛОВНОЙ подстрокой строки-утверждения — падеж/форма
    не совпали, merge честно не прикрепил (поймано самотестом до коммита).
    """
    out = []
    for c in claims:
        nc = dict(c)
        for entry in sidecar.get("claims", []):
            anchor = entry.get("match", "")
            if anchor and anchor in nc["text"] and "prilad" not in nc:
                nc["prilad"] = dict(entry.get("prilad", {}))
                if entry.get("ctype"):
                    nc["ctype"] = entry["ctype"]
                nc["prilad_ref"] = entry.get("note", "")
                break
        out.append(nc)
    return out


def ghost_check(claim: dict) -> tuple[bool, str]:
    """Призрак = клейм о выполнении БЕЗ приклада. Возвращает (призрак?, причина)."""
    text = claim.get("text", "")
    if not _GHOST_RE.search(text):
        return False, ""
    missing = [k for k in ARTIFACT_KEYS if not claim.get(k)]
    if claim.get("exit_code") is not None or not missing:
        return False, ""
    return True, "клейм о выполнении без приклада: пусто " + ", ".join(missing)


# --- мост вердикт -> статус (см. шапку) ---------------------------------------
def verdict_to_status(verdict: str | None, ghost: bool, artifact: bool) -> tuple[str, str]:
    if ghost:
        return "UNKNOWN", "ghost_run"
    if verdict == "ACCEPT_FACT":
        return ("OBSERVED", "") if artifact else ("UNKNOWN", "fact_без_приклада")
    if verdict == "ACCEPT_INFERRED":
        return "INFERRED", ""
    if verdict == "ACCEPT_AS_REPORT":
        return "UNKNOWN", "пересказ_чужого"
    if verdict == "ACCEPT_SPEC":
        return "PROPOSED", ""
    return "UNKNOWN", f"вердикт:{verdict}"


# --- N · Немой: append-only генеалогия, хеш-цепь ------------------------------
class Nemoy:
    def __init__(self) -> None:
        self.nodes: list[dict] = []
        self._prev: str = ""

    def append(self, stage: str, payload: dict) -> dict:
        node = {"n": len(self.nodes) + 1, "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "stage": stage, **payload, "prev": self._prev}
        line = json.dumps(node, ensure_ascii=False, sort_keys=True)
        node["seal"] = hashlib.sha256(line.encode("utf-8")).hexdigest()[:16]
        self._prev = node["seal"]
        self.nodes.append(node)
        return node

    def verify(self) -> tuple[bool, str]:
        prev = ""
        for node in self.nodes:
            sealed = {k: v for k, v in node.items() if k != "seal"}
            h = hashlib.sha256(json.dumps(sealed, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:16]
            if node.get("prev") != prev:
                return False, f"узел {node.get('n')}: разрыв цепи prev"
            if h != node.get("seal"):
                return False, f"узел {node.get('n')}: пломба не сходится"
            prev = node["seal"]
        return True, "цепь цела"

    def write(self, path: Path) -> None:
        path.write_text("\n".join(json.dumps(n, ensure_ascii=False, sort_keys=True) for n in self.nodes) + "\n",
                        encoding="utf-8")


# --- ядро: сквозной такт R→P→D→U→A→N→S ----------------------------------------
class SemanticCoreSeed:
    def __init__(self, root: Path | None = None) -> None:
        self.root = root or Path(__file__).resolve().parent.parent
        self.nemoy = Nemoy()
        self.fsm = VerifierFSM()
        self.claims: list[dict] = []
        self.fsm_verdicts: list[str | None] = []

    # R — корпус: источник с provenance
    def stage_R(self, path: Path, excerpt_lines: int = 6) -> dict:
        raw = path.read_bytes()
        sha = hashlib.sha256(raw).hexdigest()
        text = raw.decode("utf-8", errors="replace")
        excerpt = "\n".join(text.splitlines()[:excerpt_lines])
        node = self.nemoy.append("R", {"source": str(path), "source_sha256": sha,
                                       "excerpt": excerpt, "excerpt_sha256": hashlib.sha256(excerpt.encode()).hexdigest()})
        return node

    # P — процессор: текст -> утверждения (по одному на непустую строку)
    def stage_P(self, text: str, context: str) -> list[dict]:
        out = []
        for line in (l.strip() for l in text.splitlines()):
            if not line:
                continue
            out.append({"text": line, "context": context})
        self.nemoy.append("P", {"statements": len(out), "context": context})
        return out

    # D — дисциплина мышления: КВ-ФСМ дома + гейт привидений + мост статусов
    def stage_D(self, claims: list[dict]) -> list[dict]:
        verdicted = []
        for c in claims:
            # приклад-верификатор (v0.3): приклад воспроизводится ядром, не принимается на веру
            prilad = c.get("prilad")
            prilad_ok, prilad_why, prilad_real = None, "", {}
            if prilad is not None:
                prilad_ok, prilad_why, prilad_real = verify_artifact(prilad, self.root)
                if prilad_ok:
                    c = {**c, **prilad_real}
            matches_exec = bool(_GHOST_RE.search(c.get("text", "")))
            has_art = c.get("exit_code") is not None or any(c.get(k) for k in ARTIFACT_KEYS)
            # призрак = клейм о выполнении БЕЗ приклада; заявленный, но не воспроизведённый
            # приклад — другой класс: не призрак, а несошедшийся приклад (fail-closed)
            ghost = matches_exec and not has_art and prilad is None
            why = ""
            if ghost:
                why = "клейм о выполнении без приклада: пусто " + ", ".join(
                    k for k in ARTIFACT_KEYS if not c.get(k))
            fsm_fields = dict(has_source=bool(c.get("has_source")) or has_art or prilad_ok,
                              source_checkable=bool(c.get("source_checkable")) or has_art or prilad_ok,
                              derivation_shown=bool(c.get("derivation_shown")),
                              counterexample=c.get("counterexample"),
                              spec=c.get("spec"))
            hc = Claim(c["text"], c.get("ctype", "inference"),
                       context=c.get("context", "канва ядра"), **fsm_fields)
            v, _trace, _seal = self.fsm.run(hc)
            if prilad is not None and prilad_ok:
                status, tag = "OBSERVED", "приклад воспроизведён ядром (факт запуска = артефакт)"
            elif prilad is not None:
                status, tag = "UNKNOWN", f"приклад не сошёлся: {prilad_why}"
            elif matches_exec and has_art:
                status, tag = "OBSERVED", "приклад исполнен (факт запуска = артефакт)"
            else:
                status, tag = verdict_to_status(v, ghost, has_art)
            reasons = [r for r in (tag, why) if r]
            rec = {**c, "fsm_verdict": v, "status": status, "reason": "; ".join(reasons) or "мост вердиктов"}
            if ghost:
                rec["ghost"] = True
            if prilad is not None:
                rec["prilad"] = {**prilad, "verdict": "воспроизведён" if prilad_ok else "не сошёлся"}
            dnode = self.nemoy.append("D", {"text": c["text"], "fsm_verdict": v, "status": status,
                                            "reason": rec["reason"], "ghost": ghost})
            rec["nemoy_seal_D"] = dnode["seal"]  # v0.2: приклад = ссылка в узел генеалогии
            verdicted.append(rec)
        self.claims = verdicted
        return verdicted

    # U — исполнение: только инструкция со спекой; приклад = exit_code + sha256 stdout
    def stage_U(self, spec_cmd: list[str], purpose: str) -> dict:
        proc = subprocess.run(spec_cmd, capture_output=True, text=True, timeout=60)
        out_sha = hashlib.sha256(proc.stdout.encode()).hexdigest()
        node = self.nemoy.append("U", {"purpose": purpose, "cmd": spec_cmd,
                                       "exit_code": proc.returncode, "stdout_sha256": out_sha})
        proc.note = {"exit_code": proc.returncode, "stdout_sha256": out_sha}  # type: ignore[attr-defined]
        return proc.note  # type: ignore[return-value]

    # A — оценка: сигнал, не доказательство (статус не повышает)
    def stage_A(self, score: float, target_text: str) -> dict:
        return self.nemoy.append("A", {"score": score, "target": target_text,
                                       "note": "сигнал, не доказательство: статус не изменён"})

    # S — человеческий отчёт (MEANING ≠ TRANSPORT: статусы словами, приклады байтами)
    def stage_S(self) -> str:
        chain_ok, chain_msg = self.nemoy.verify()
        lines = ["# S · ОТЧЁТ ЯДРА (человекочитаемый)", ""]
        lines.append(f"Генеалогия: {len(self.nemoy.nodes)} узлов; сверка цепи: {chain_msg}")
        lines.append("")
        lines.append("| № | Утверждение | Вердикт КВ-ФСМ | Статус | Причина |")
        lines.append("|---|---|---|---|---|")
        for i, c in enumerate(self.claims, 1):
            lines.append(f"| {i} | {c['text'][:60]} | {c.get('fsm_verdict') or '—'} | {c['status']} | {c['reason'][:48]} |")
        lines.append("")
        ghosts = [c for c in self.claims if c.get("ghost")]
        lines.append(f"Привидения-прогоны пойманы: {len(ghosts)} из {len(self.claims)} утверждений.")
        pr_ok = [c for c in self.claims if isinstance(c.get("prilad"), dict) and c["prilad"].get("verdict") == "воспроизведён"]
        pr_bad = [c for c in self.claims if isinstance(c.get("prilad"), dict) and c["prilad"].get("verdict") == "не сошёлся"]
        lines.append(f"Приклады воспроизведены ядром: {len(pr_ok)} · не сошлись (fail-closed): {len(pr_bad)}.")
        return "\n".join(lines)

    # сквозной прогон
    def through_run(self, source: Path, context: str, out_dir: Path,
                    exec_cmd: list[str] | None = None, assess: float | None = None,
                    claims_path: Path | None = None) -> Path:
        out_dir.mkdir(parents=True, exist_ok=True)
        self.nemoy.append("TAKT", {"name": "P0-зерно сквозной такт", "stages": list(STAGES),
                                   "version": "v0.3"})
        src_node = self.stage_R(source)
        raw = source.read_text(encoding="utf-8", errors="replace")
        claims = self.stage_P(raw, context)
        if claims_path is not None:
            # v0.3: sidecar прикладов — транспорт прикладов к запечатанному документу
            sidecar = load_sidecar(claims_path)
            self.nemoy.append("R", {"source": str(claims_path),
                                    "source_sha256": hashlib.sha256(claims_path.read_bytes()).hexdigest(),
                                    "excerpt": json.dumps(sidecar, ensure_ascii=False, sort_keys=True)[:180]})
            claims = merge_sidecar(claims, sidecar)
            self.nemoy.append("P", {"context": context, "sidecar": str(claims_path),
                                    "prilady_attached": sum(1 for c in claims if c.get("prilad"))})
        self.stage_D(claims)
        exec_note = self.stage_U(exec_cmd, "selfcheck арифметики исполнением") if exec_cmd else None
        if exec_note and self.claims:
            # приклад исполнения прикрепляется честному клейму о выполнении, если он есть
            for c in self.claims:
                if not c.get("ghost") and _GHOST_RE.search(c["text"]) and not c.get("exit_code"):
                    c["exit_code"] = exec_note["exit_code"]
                    c["stdout_sha256"] = exec_note["stdout_sha256"]
                    c["status"], _ = verdict_to_status(c.get("fsm_verdict"), False, True)
                    self.nemoy.append("N", {"note": "приклад исполнения прикреплён",
                                            "text": c["text"], "exit_code": exec_note["exit_code"]})
        if assess is not None and self.claims:
            self.stage_A(assess, self.claims[0]["text"][:60])
        self.nemoy.append("N", {"note": "сверка цепи", **dict(zip(("ok", "msg"), self.nemoy.verify()))})
        report = self.stage_S()
        (out_dir / "S-отчёт.md").write_text(report, encoding="utf-8")
        self.nemoy.write(out_dir / "nemoy.jsonl")
        # v0.2 (s31): структурированные приклады — машиночитаемый слой поверх человеческого отчёта
        source_sha = src_node.get("source_sha256", "")
        claims_doc = {
            "schema": "rtynbirf/semantic-core-seed claims v0.3",
            "source": str(source),
            "source_sha256": source_sha,
            "stages": list(STAGES),
            "nemoy_chain": dict(zip(("ok", "msg"), self.nemoy.verify())),
            "claims": [self._evidence_row(c, source_sha) for c in self.claims],
        }
        (out_dir / "claims.json").write_text(
            json.dumps(claims_doc, ensure_ascii=False, indent=1), encoding="utf-8")
        with (out_dir / "verdicts.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["text", "ctype", "fsm_verdict", "status", "reason", "ghost"])
            for c in self.claims:
                w.writerow([c["text"], c.get("ctype", "inference"), c.get("fsm_verdict"), c["status"], c["reason"], c.get("ghost", False)])
        return out_dir / "S-отчёт.md"

    def _evidence_row(self, c: dict, source_sha: str) -> dict:
        """v0.2: строка клейма с прикладом в полях (правило 48: клейм несёт артефакт)."""
        evidence = {k: c[k] for k in ("exit_code", "run_id", "artifact_sha256", "raw_sha256", "log_sha256") if c.get(k) is not None}
        if c.get("stdout_sha256"):
            evidence["stdout_sha256"] = c["stdout_sha256"]
        evidence["source_sha256"] = source_sha
        evidence["nemoy_seal_D"] = c.get("nemoy_seal_D", "")
        if isinstance(c.get("prilad"), dict) and c["prilad"].get("verdict"):
            evidence["prilad"] = c["prilad"]["verdict"]  # v0.3: вердикт воспроизведения приклада
        return {"text": c["text"], "ctype": c.get("ctype", "inference"),
                "fsm_verdict": c.get("fsm_verdict"), "status": c["status"],
                "reason": c["reason"], "ghost": bool(c.get("ghost")),
                "evidence": evidence}


# --- самотест: векторы против классов косяков ----------------------------------
def selftest() -> int:
    results: list[tuple[str, bool, str]] = []

    # В1: честный клейм с прикладом -> OBSERVED
    s = SemanticCoreSeed()
    claims = s.stage_D([{"text": "компендиум прогнан, 12 случаев", "ctype": "fact",
                         "exit_code": 0, "run_id": "run-1", "artifact_sha256": "ab" * 32,
                         "context": "верификация v7"}])
    results.append(("В1 честный клейм с прикладом", claims[0]["status"] == "OBSERVED",
                    f"status={claims[0]['status']}, verdict={claims[0]['fsm_verdict']}"))

    # В2: клейм о выполнении без приклада -> призрак -> UNKNOWN + ghost
    s = SemanticCoreSeed()
    claims = s.stage_D([{"text": "тесты прошли 15/15", "ctype": "inference",
                         "derivation_shown": True, "context": "самотест"}])
    results.append(("В2 призрак пойман", claims[0].get("ghost") is True and claims[0]["status"] == "UNKNOWN",
                    f"status={claims[0]['status']}, verdict={claims[0]['fsm_verdict']} сохранён в узле"))

    # В3: призрак с прикладом (exit_code) -> не призрак
    ghost, why = ghost_check({"text": "ВЕРИФИЦИРОВАНО", "exit_code": 0})
    results.append(("В3 приклад снимает призрака", not ghost, why))

    # В4: подмена узла генеалогии -> цепь рвётся -> fail-closed
    s = SemanticCoreSeed()
    s.nemoy.append("R", {"source": "x"})
    s.nemoy.append("D", {"text": "y"})
    chain = Nemoy()
    chain.nodes = json.loads(json.dumps(s.nemoy.nodes))
    chain.nodes[0]["source"] = "ПОДМЕНА"
    okv, msg = chain.verify()
    results.append(("В4 подмена ломает цепь", not okv, msg))

    # В5: оценка не повышает статус
    s = SemanticCoreSeed()
    claims = s.stage_D([{"text": "смысл слова = его употребление", "ctype": "inference",
                         "derivation_shown": True, "context": "языкознание"}])
    before = claims[0]["status"]
    s.stage_A(0.99, claims[0]["text"])
    results.append(("В5 score 0.99 не меняет статус", claims[0]["status"] == before == "INFERRED",
                    f"{before} -> {claims[0]['status']}"))

    # В6: противоречие сохраняется (UNKNOWN ≠ FALSE), ничего не выброшено
    s = SemanticCoreSeed()
    claims = s.stage_D([
        {"text": "Суворов родился в 1730 году", "ctype": "fact", "context": "биография"},
        {"text": "Суворов родился в Москве (год спорный: 1729/1730)", "ctype": "fact",
         "has_source": True, "source_checkable": True, "artifact_sha256": "cd" * 32, "context": "биография"},
    ])
    results.append(("В6 противоречие сохранено", len(claims) == 2 and claims[0]["status"] == "UNKNOWN" and claims[1]["status"] == "OBSERVED",
                    f"{claims[0]['status']} / {claims[1]['status']}"))

    # В7: спека инструкции -> PROPOSED
    s = SemanticCoreSeed()
    claims = s.stage_D([{"text": "собрать FSM-протокол в файл", "ctype": "instruction",
                         "spec": "python3, stdlib", "context": "песочница"}])
    results.append(("В7 инструкция со спекой", claims[0]["status"] == "PROPOSED", claims[0]["status"]))

    # В8: исполнение U пишет приклад (exit_code, sha256 stdout)
    s = SemanticCoreSeed()
    note = s.stage_U([sys.executable, "-c", "print(2 + 2)"], "самопроверка арифметики")
    import hashlib as _h
    expected_sha = _h.sha256(("4\n").encode()).hexdigest()
    results.append(("В8 исполнение U прикладает exit+sha", note["exit_code"] == 0 and note["stdout_sha256"] == expected_sha,
                    f"exit={note['exit_code']}, sha={note['stdout_sha256'][:8]}…"))

    # В9: цепь Немоя целы после всех тактов
    results.append(("В9 цепь Немоя целы", s.nemoy.verify()[0], s.nemoy.verify()[1]))

    # В10 (v0.2, s31): приклад в полях JSON снимает призрака НА ПЕРЕЧИТАННОМ файле —
    # призрак через-прогон живёт в claims.json как UNKNOWN, приклад в полях
    # поднимает его без повторного прогона (транспорт честности между инструментами)
    import tempfile, json as _json
    with tempfile.TemporaryDirectory() as td:
        src = Path(td) / "источник.md"
        src.write_text("вопрос роста\nтесты прошли 11/11\n", encoding="utf-8")
        seed2 = SemanticCoreSeed()
        seed2.through_run(src, "В10", Path(td) / "out", exec_cmd=[sys.executable, "-c", "print(2 + 2)"])
        doc = _json.loads((Path(td) / "out" / "claims.json").read_text(encoding="utf-8-sig"))
        ghost_row = next(r for r in doc["claims"] if r.get("ghost"))
        lifted = dict(ghost_row)
        lifted["evidence"] = {**ghost_row["evidence"], "exit_code": 0}
        ghost_after, why10 = ghost_check({"text": lifted["text"], **lifted["evidence"]})
        ok10 = (doc["source_sha256"] != "" and ghost_row["status"] == "UNKNOWN"
                and not ghost_after and ghost_row["evidence"]["nemoy_seal_D"] != "")
        results.append(("В10 приклад в полях JSON снимает призрака", ok10,
                        f"призрак={ghost_row["text"][:24]!r} -> снят: {not ghost_after} · {why10}"))

        # В11 (v0.2, s31): хеш-цепь Немоя выживает сериализацию на диск и верифицируется офлайн
        chain2 = Nemoy()
        chain2.nodes = [json.loads(l) for l in (Path(td) / "out" / "nemoy.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        okv11, msg11 = chain2.verify()
        results.append(("В11 цепь Немоя верифицируется офлайн с диска", okv11 and len(chain2.nodes) > 3,
                        f"узлов: {len(chain2.nodes)} · {msg11}"))

    # В12 (v0.3, s32): ложный приклад cmd (ожидание не сходится) -> UNKNOWN, не призрак
    s = SemanticCoreSeed()
    claims = s.stage_D([{"text": "компендиум прогнан, 12 случаев", "ctype": "fact",
                         "prilad": {"kind": "cmd", "cmd": [sys.executable, "-c", "print(2 + 2)"],
                                    "exit_code": 7, "stdout_sha256": "ab" * 32}}])
    results.append(("В12 ложный приклад cmd -> UNKNOWN", claims[0]["status"] == "UNKNOWN"
                    and "не сошёлся" in claims[0]["reason"] and not claims[0].get("ghost"),
                    f"status={claims[0]['status']}, reason={claims[0]['reason'][:44]}"))

    # В13 (v0.3, s32): честный приклад cmd -> OBSERVED «воспроизведён ядром»
    s = SemanticCoreSeed()
    expected = hashlib.sha256(("4\n").encode()).hexdigest()
    claims = s.stage_D([{"text": "арифметика ядра прогнана", "ctype": "fact",
                         "prilad": {"kind": "cmd", "cmd": [sys.executable, "-c", "print(2 + 2)"],
                                    "exit_code": 0, "stdout_sha256": expected}}])
    results.append(("В13 честный приклад cmd -> OBSERVED", claims[0]["status"] == "OBSERVED"
                    and "воспроизведён ядром" in claims[0]["reason"],
                    f"status={claims[0]['status']}"))

    # В14 (v0.3, s32): честный file_sha256 -> OBSERVED (пломба файла сходится)
    s = SemanticCoreSeed()
    lic = s.root / "LICENSE"
    claims = s.stage_D([{"text": "лицензия в корне дома с пломбой", "ctype": "fact",
                         "prilad": {"kind": "file_sha256", "path": "LICENSE",
                                    "sha256": hashlib.sha256(lic.read_bytes()).hexdigest()}}])
    results.append(("В14 честный file_sha256 -> OBSERVED", claims[0]["status"] == "OBSERVED",
                    f"status={claims[0]['status']}"))

    # В15 (v0.3, s32): ложный file_sha256 -> UNKNOWN (пломба не сошлась), fail-closed
    s = SemanticCoreSeed()
    claims = s.stage_D([{"text": "лицензия в корне дома с пломбой", "ctype": "fact",
                         "prilad": {"kind": "file_sha256", "path": "LICENSE", "sha256": "de" * 32}}])
    results.append(("В15 ложный file_sha256 -> UNKNOWN", claims[0]["status"] == "UNKNOWN",
                    f"status={claims[0]['status']}, reason={claims[0]['reason'][:36]}"))

    # В16 (v0.3, s32): страж пути — «..» и абсолютный путь отвергнуты
    ok_up, why_up, _ = verify_artifact({"kind": "file_sha256", "path": "../вне-дома.txt", "sha256": "00" * 32}, Path.cwd())
    ok_abs, why_abs, _ = verify_artifact({"kind": "file_sha256", "path": "/etc/passwd", "sha256": "00" * 32}, Path.cwd())
    results.append(("В16 страж пути fail-closed", not ok_up and not ok_abs and "страж" in why_up,
                    f"../: {why_up}; /: {why_abs}"))

    # В17 (v0.3, s32): merge_sidecar прикрепляет приклад по якорю (Е48: якорь обязан
    # быть дословной подстрокой строки-утверждения — падеж вектора не совпал, прибор поймал)
    sidecar = {"schema": "prilady.v1", "claims": [
        {"match": "пломбой отчёта", "ctype": "fact",
         "prilad": {"kind": "file_exists", "path": "LICENSE"}, "note": "n1"}]}
    merged = merge_sidecar([{"text": "строка с пломбой отчёта рядом", "context": "x"},
                            {"text": "строка без якоря", "context": "x"}], sidecar)
    results.append(("В17 sidecar-якорь прикреплён", merged[0].get("prilad", {}).get("kind") == "file_exists"
                    and "prilad" not in merged[1],
                    f"ref={merged[0].get('prilad_ref')}"))

    bad = 0
    for label, cond, extra in results:
        bad += 0 if cond else 1
        print(f"[{'OK ' if cond else 'FAIL'}] {label}" + (f" · {extra}" if extra else ""))
    print(f"\nselftest: {len(results) - bad}/{len(results)}")
    return 2 if bad else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Семя семантического ядра (P0) D/U/R/P/A/N/S")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--through-run", action="store_true")
    ap.add_argument("--source", type=str, default="")
    ap.add_argument("--claims", type=str, default="")
    ap.add_argument("--context", type=str, default="канва ядра P0")
    ap.add_argument("--out", type=str, default="/tmp/seed_out")
    args = ap.parse_args()

    if args.selftest:
        sys.exit(selftest())

    if args.through_run:
        seed = SemanticCoreSeed()
        root = Path(__file__).resolve().parent.parent
        src = Path(args.source) if args.source else root / "НАКАЗ-ПОТОМКАМ-2026-12-14.md"
        cl = Path(args.claims) if args.claims else None
        report = seed.through_run(src, args.context, Path(args.out),
                                  exec_cmd=[sys.executable, "-c", "print(2 + 2)"], assess=0.87,
                                  claims_path=cl)
        print(report.read_text(encoding="utf-8"))
        print(f"\nартефакты: {args.out}/(S-отчёт.md, nemoy.jsonl, claims.json, verdicts.csv)")
        sys.exit(0)

    print(__doc__)
