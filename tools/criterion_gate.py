#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЗАКОН КРИТЕРИЯ · Ст. 1 — исполимый КРИТЕРИЙ-ГЕЙТ.

Вердикт по явному манифесту критериев (JSON) на точном head PR:
PASS / FAIL / UNKNOWN / BLOCKED — дословно Статьи 1 и 5.

Критерии Ст. 1, сведённые к проверяемым утверждениям:
  зелёные проверки на точном HEAD  -> head_checks_green
  mergeable                         -> mergeable_clean
  отсутствие защищённых путей      -> diff_bounds (allowed/forbidden globs)
  границы диффа                    -> diff_bounds (max_files)
  не позади базы                   -> not_behind_base
  база = main, PR открыт           -> pr_open_on_base_branch
  head = зафиксированный SHA       -> exact_head_pinned

Ст. 6, машина-ветвь: вердикт воспроизводим любым исполнителем — гейт
идемпотентен, публичные репо читаются анонимным GitHub API (GH_TOKEN
из окружения опционален и нужен только для лимитов), свидетельства
(URL проверок) пишутся в каждую строку вердикта.

Тир манифеста:
  machine_reproducible — гейт выносит полный вердикт сам;
  independent_live     — гейт честно возвращает BLOCKED: принятие
                         требует независимых/живых свидетельств
                         (реальный staging-раунд, независимый ревьюер),
                         которых эта машина здесь не имеет. Это граница
                         (Ст. 1: BLOCKED не превращается в PASS), не отказ.

Запуск:
  python3 tools/criterion_gate.py law/manifests/<манифест>.json
  GH_TOKEN=... python3 tools/criterion_gate.py <манифест>.json \
      [--append-ledger criterion_ledger.jsonl]

Выход: 0 = PASS · 1 = FAIL · 2 = UNKNOWN · 3 = BLOCKED.
Токен — только из окружения (АКСИОМА 4: ноль следов в файлах/логах).
"""
from __future__ import annotations

import argparse
import fnmatch
import json
from pathlib import Path
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone

GITHUB_API = "https://api.github.com"
EXIT = {"PASS": 0, "FAIL": 1, "UNKNOWN": 2, "BLOCKED": 3}
TIERS = ("machine_reproducible", "independent_live")
REQUIRED_KEYS = ("repo", "pr", "base_branch", "tier", "max_files", "allowed_paths")


class ApiError(Exception):
    """Сетевая/API-ошибка: честный UNKNOWN, не FAIL (UNKNOWN ≠ FALSE)."""


class HttpApi:
    """Тонкий клиент GitHub API; токен только из окружения."""

    def __init__(self, token: str | None = None):
        self.token = token or os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")

    def get(self, path: str) -> dict:
        req = urllib.request.Request(GITHUB_API + path, headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "criterion-gate",
        })
        if self.token:
            req.add_header("Authorization", f"Bearer {self.token}")
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            raise ApiError(f"HTTP {e.code} on {path}") from e
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            raise ApiError(f"network error on {path}: {e}") from e


def load_manifest(path: str) -> dict:
    # BOM — silent killer: читаем utf-8-sig (канон дома, урок lex-naturae A-82)
    with open(path, encoding="utf-8-sig") as f:
        m = json.load(f)
    missing = [k for k in REQUIRED_KEYS if k not in m]
    if missing:
        raise ValueError(f"манифест без обязательных ключей: {', '.join(missing)}")
    if m["tier"] not in TIERS:
        raise ValueError(f"tier должен быть одним из {TIERS}, получен {m['tier']!r}")
    if not isinstance(m["allowed_paths"], list) or not m["allowed_paths"]:
        raise ValueError("allowed_paths должен быть непустым списком glob-шаблонов")
    if not isinstance(m["max_files"], int) or m["max_files"] < 1:
        raise ValueError("max_files должен быть целым ≥ 1")
    return m


def _verdict_of(fails: list, unknowns: list) -> str:
    if unknowns:
        return "UNKNOWN"
    if fails:
        return "FAIL"
    return "PASS"


def evaluate(manifest: dict, api) -> dict:
    """Ядро гейта: манифест + API -> запись вердикта в формате Ст. 5."""
    repo, pr_no = manifest["repo"], manifest["pr"]
    pr_url = f"https://github.com/{repo}/pull/{pr_no}"
    checks: list = []
    fails: list = []
    unknowns: list = []
    details: list = []

    def record(name: str, ok: bool, evidence: str, pending: bool = False, why: str = ""):
        checks.append({"name": name, "pass": bool(ok), "evidence_url": evidence})
        if not ok:
            (unknowns if pending else fails).append(name)
        if why:
            details.append(why)

    # Тир independent_live: честная граница — гейт не может выдать PASS.
    if manifest["tier"] == "independent_live":
        return {
            "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "repo": repo, "pr": pr_no, "head_sha": None,
            "verdict": "BLOCKED",
            "action": manifest.get("action", "criterion gate: independent_live tier"),
            "checks": [{"name": "tier_independent_live_requires_external_evidence",
                        "pass": False, "evidence_url": pr_url}],
            "merged": False,
            "note": "Манифест объявляет тир independent_live: принятие требует "
                    "независимых/живых свидетельств (например, реальный staging-раунд "
                    "или независимый ревьюер), которые эта машина предоставить не может. "
                    "BLOCKED — честное состояние Ст. 1; машина-ветвь Ст. 6 здесь "
                    "недостаточна. " + manifest.get("note", ""),
        }

    pr = api.get(f"/repos/{repo}/pulls/{pr_no}")
    head = pr["head"]["sha"]

    # 1. PR открыт, база — main.
    record("pr_open_on_base_branch",
           pr["state"] == "open" and pr["base"]["ref"] == manifest["base_branch"], pr_url,
           why="" if pr["state"] == "open" else f"PR state={pr['state']}")

    # 2. Точный head (пин, если манифест задал ожидаемый SHA).
    expected = manifest.get("expected_head_sha")
    record("exact_head_pinned",
           (expected is None) or (expected == head),
           f"https://github.com/{repo}/commit/{head}",
           why="" if expected in (None, head) else f"head {head[:12]} ≠ пин {expected[:12]}")

    # 3. Зелёные проверки на точном HEAD.
    cr = api.get(f"/repos/{repo}/commits/{head}/check-runs")
    runs = cr.get("check_runs", [])
    if not runs:  # fallback: workflow runs по head_sha
        wr = api.get(f"/repos/{repo}/actions/runs?head_sha={head}&per_page=100")
        runs = [{"name": r["name"], "status": r["status"],
                 "conclusion": r["conclusion"], "html_url": r["html_url"]}
                for r in wr.get("workflow_runs", [])]
    if not runs:
        record("head_checks_green", False,
               f"https://github.com/{repo}/commit/{head}", pending=True,
               why="на head нет ни одной проверки — CI не стартовал или пути не затронуты")
    else:
        pending = [r for r in runs if r.get("status") != "completed"]
        bad = [r for r in runs if r.get("status") == "completed" and r.get("conclusion") != "success"]
        if pending:
            record("head_checks_green", False, pending[0].get("html_url", pr_url), pending=True,
                   why=f"незавершённые проверки: {', '.join(r['name'] for r in pending[:5])}")
        elif bad:
            record("head_checks_green", False, bad[0].get("html_url", pr_url),
                   why=f"красные проверки: {', '.join(r['name'] for r in bad[:5])}")
        else:
            record("head_checks_green", True, runs[0].get("html_url", pr_url))

    # 4. Mergeable + clean.
    if pr.get("mergeable") is None:
        record("mergeable_clean", False, pr_url, pending=True,
               why="GitHub ещё вычисляет mergeable")
    else:
        record("mergeable_clean",
               pr["mergeable"] is True and pr.get("mergeable_state") == "clean", pr_url,
               why=f"mergeable={pr['mergeable']} state={pr.get('mergeable_state')}")

    # 5. Не позади базы (урок PR #89: behind = интеграционный блокер).
    cmp = api.get(f"/repos/{repo}/compare/{manifest['base_branch']}...{head}")
    behind, ahead = cmp.get("behind_by"), cmp.get("ahead_by", 0)
    record("not_behind_base", behind == 0 and ahead >= 1,
           cmp.get("html_url", pr_url),
           why=f"ahead {ahead} / behind {behind}")

    # 6. Границы диффа: только разрешённые пути, не больше max_files.
    files, page = [], 1
    while page <= 5:
        batch = api.get(f"/repos/{repo}/pulls/{pr_no}/files?per_page=100&page={page}")
        files.extend(f["filename"] for f in batch)
        if len(batch) < 100:
            break
        page += 1
    allowed = manifest["allowed_paths"]
    forbidden = manifest.get("forbidden_paths", [])
    stray = [f for f in files
             if not any(fnmatch.fnmatch(f, g) for g in allowed)
             or any(fnmatch.fnmatch(f, g) for g in forbidden)]
    record("diff_bounds",
           len(files) <= manifest["max_files"] and not stray,
           pr_url,
           why=(f"вне границ: {', '.join(stray[:5])}" if stray else "")
               + (f"; файлов {len(files)} > max {manifest['max_files']}"
                  if len(files) > manifest["max_files"] else ""))

    verdict = _verdict_of(fails, unknowns)
    return {
        "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "repo": repo, "pr": pr_no, "head_sha": head,
        "verdict": verdict,
        "action": manifest.get("action", "criterion gate: verdict by explicit manifest"),
        "checks": checks,
        "merged": False,
        "note": ("; ".join(details) if details else
                 "все критерии манифеста выполнены на точном head") +
                ". Тир machine_reproducible: независимость по Ст. 6 обеспечена "
                "воспроизводимостью вердикта любым исполнителем по записанным "
                "свидетельствам. " + manifest.get("note", ""),
    }


def main(argv: list) -> int:
    p = argparse.ArgumentParser(description="КРИТЕРИЙ-ГЕЙТ (Ст. 1/5/6)")
    p.add_argument("manifest", help="путь к JSON-манифесту критериев")
    p.add_argument("--append-ledger", metavar="FILE",
                   help="дописать вердикт append-only в журнал (Ст. 5)")
    args = p.parse_args(argv)

    try:
        manifest = load_manifest(args.manifest)
    except (ValueError, OSError, json.JSONDecodeError) as e:
        print(f"FAIL: манифест нечитаем — {e}")
        return EXIT["FAIL"]

    try:
        entry = evaluate(manifest, HttpApi())
    except ApiError as e:
        entry = {
            "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "repo": manifest["repo"], "pr": manifest["pr"], "head_sha": None,
            "verdict": "UNKNOWN",
            "action": "criterion gate: API недоступен",
            "checks": [{"name": "api_reachable", "pass": False,
                        "evidence_url": GITHUB_API}],
            "merged": False,
            "note": f"честный UNKNOWN (не FAIL): {e}. Повторить прогон; "
                    "свидетельства не собраны, вердикт не вынесен.",
        }

    line = json.dumps(entry, ensure_ascii=False)
    print(line)
    print(f"\nВЕРДИКТ: {entry['verdict']} — repo {entry['repo']} PR #{entry['pr']}"
          + (f" head {entry['head_sha'][:12]}" if entry.get("head_sha") else ""),
          file=sys.stderr)

    if args.append_ledger:
        # Запись в журнале — сцепленная (n/prev/h): issue #81, Ст. 5.
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from criterion_ledger import append_entry
        entry = append_entry(args.append_ledger, entry)
        print(f"записано append-only (в цепи, n={entry.get('n')}, "
              f"h={entry.get('h', '')[:12]}…) в {args.append_ledger}",
              file=sys.stderr)

    return EXIT[entry["verdict"]]


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
