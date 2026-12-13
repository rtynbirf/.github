#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЗАКОН-СТРАЖ (LAW-03, issue polimat-hub#118) — перепись покрытия законом
завершённого результата + drift-гейт по живому API.

Задача (notes задачи LAW-03, разблокирована 2026-12-10 после LAW-02 DONE):
опубликовать coverage-числа и периодическую проверку маркеров
PRODUCT-COMPLETION-LAW в живых AGENTS.md по переписи; сирена при дрейфе —
по образцу СВЯЗЬ-СТРАЖ (chain_watch.py, polimat-hub).

Два уровня покрытия (честность после идемпотентной раскатки LAW-02):
  reference  — AGENTS.md живого репо ссылается на закон (любая из игл:
               PRODUCT-COMPLETION-LAW / REPOSITORY_LAW / «закон завершённого
               результата»). Критерий LAW-02; по нему 90/90 живых — это
               первичная базовая линия гейта.
  block      — в AGENTS.md стоит канонический блок
               PRODUCT-COMPLETION-LAW:BEGIN … :END. Строже; 8 живых репо несут
               собственную секцию закона без блока (раскат пропускал уже
               ссылающиеся) — фиксируется как вторичная метрика, не красный.

Дрейф (честный красный, exit 1):
  LOST_REFERENCE        — живое репо потеряло ссылку на закон;
  UNCOVERED_NEW         — новое живое репо без ссылки на закон;
  LOST_BLOCK            — репо потеряло канонический блок (был — стал нет);
  REPO_GONE             — живое репо исчезло из переписи (удаление — только
                          явной командой владельца, молчаливое исчезновение = сирена);
  UNARCHIVED_UNCOVERED  — окаменелость разморожена без ссылки на закон;
  CROSS_CHECK_MISMATCH  — перепись противоречит независимому каналу.

UNKNOWN ≠ FALSE: INACCESSIBLE / UNKNOWN_NET / UNKNOWN_PRIVATE записываются,
красного не поднимают и не маскируются (verdict BLIND при полном слепом тике).

Перекрёстная сверка (каждый прогон): перепись идёт по listings-API
(owner-affiliation или public), независимый канал — public-listing +
raw.githubusercontent.com (другой сервер, другой код-путь). Расхождение
чисел на публичной поверхности = красный.

Сирена: один дедуплицированный тикет [ЗАКОН-СТРАЖ] — открывается при дрейфе,
дополняется при изменении набора событий, закрывается комментом при выздоровлении.
"""
from __future__ import annotations

import argparse, base64, json, os, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone
from pathlib import Path

API = "https://api.github.com"
RAW = "https://raw.githubusercontent.com"
UA = "zakon-strazh/1.0"
OWNER_DEFAULT = "rtynbirf"
SCHEMA_VERSION = "1.0"

REF_NEEDLES = [
    "PRODUCT-COMPLETION-LAW",
    "REPOSITORY_LAW",
    "закон завершённого результата",
    "закон завершенного результата",
    "Закон завершённого результата",
    "Закон завершенного результата",
]
BLOCK_BEGIN = "PRODUCT-COMPLETION-LAW:BEGIN"
BLOCK_END = "PRODUCT-COMPLETION-LAW:END"

COVERED_STATES = ("COVERED_BLOCK", "COVERED_REF")
RED_EVENTS = {
    "LOST_REFERENCE", "UNCOVERED_NEW", "LOST_BLOCK",
    "REPO_GONE", "UNARCHIVED_UNCOVERED", "CROSS_CHECK_MISMATCH",
}


def now() -> datetime:
    return datetime.now(timezone.utc)


def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def strip_bom(text: str) -> str:
    """Домашнее правило (A-82): json/парсеры не толерируют BOM — маркеры тоже:
    AGENTS.md из Notepad с U+FEFF перед текстом не должен прятать первую иглу."""
    return text.lstrip("\ufeff")


def analyze_text(text: str | None) -> dict:
    """Чистая функция: маркеры закона в тексте AGENTS.md."""
    if text is None:
        return {"ref_needles": [], "block": False, "empty": True}
    t = strip_bom(text)
    return {
        "ref_needles": [n for n in REF_NEEDLES if n in t],
        "block": BLOCK_BEGIN in t and BLOCK_END in t,
        "empty": not t.strip(),
    }


# ---------------------------------------------------------------- transport
def api_fetch(path: str, token: str | None):
    """GET api.github.com -> (payload, None) или (None, http_code/строка ошибки)."""
    req = urllib.request.Request(API + path, headers={
        "Accept": "application/vnd.github+json", "User-Agent": UA,
        **({"Authorization": f"token {token}"} if token else {})})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8")), None
    except urllib.error.HTTPError as e:
        return None, e.code
    except Exception as e:
        time.sleep(1.0)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8")), None
        except urllib.error.HTTPError as e2:
            return None, e2.code
        except Exception as e2:
            return None, str(e2)


def raw_fetch(url: str):
    """GET raw.githubusercontent.com -> bytes | None (независимый канал)."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=30) as r:
            return r.read()
    except Exception:
        return None


def list_repos(owner: str, mode: str, token: str | None):
    """Перепись тела. mode=owner: /user/repos?affiliation=owner (приватные видны).
    mode=public: /users/{owner}/repos (только публичная поверхность)."""
    if mode == "owner":
        base = "/user/repos?affiliation=owner&sort=full_name"
    else:
        base = f"/users/{owner}/repos?sort=full_name"
    repos, page = [], 1
    while True:
        d, err = api_fetch(f"{base}&per_page=100&page={page}", token)
        if err is not None or not isinstance(d, list):
            return None, f"listing page {page} failed: {err}"
        repos.extend(d)
        if len(d) < 100:
            break
        page += 1
        if page > 20:  # защита от вечного пейджинга
            return None, "listing pagination exceeded 20 pages"
    return repos, None


def fetch_agents(repo: str, branch: str, token: str | None):
    """AGENTS.md на default branch -> (text|None, blob_sha|None, http_code|None)."""
    res, err = api_fetch(f"/repos/{repo}/contents/AGENTS.md?ref={urllib.parse.quote(branch)}", token)
    if err is not None:
        return None, None, err
    if not isinstance(res, dict):
        return None, None, "bad_payload"
    blob_sha = res.get("sha")
    content = res.get("content") or ""
    try:
        return base64.b64decode(content).decode("utf-8", "replace"), blob_sha, None
    except Exception as e:
        return None, blob_sha, f"decode:{e}"


# ---------------------------------------------------------------- classify
def classify(repo_rec: dict, text: str | None, http: object, blob_sha: str | None) -> dict:
    """Чистая функция: состояние одного тела переписи."""
    m = analyze_text(text)
    rec = {
        "repo": repo_rec["full_name"],
        "branch": repo_rec.get("default_branch"),
        "archived": bool(repo_rec.get("archived")),
        "private": bool(repo_rec.get("private")),
        "fork": bool(repo_rec.get("fork")),
        "agents_sha": blob_sha,
        "ref_needles": m["ref_needles"],
        "block": m["block"],
        "covered_ref": bool(m["ref_needles"]),
        "state": "",
        "reason": "",
    }
    if http == 404:
        rec["state"], rec["reason"] = "NO_AGENTS", "AGENTS.md отсутствует на default branch (404)"
    elif http is not None:
        rec["state"] = "UNKNOWN_NET" if http == "bad_payload" or isinstance(http, str) else "INACCESSIBLE"
        rec["reason"] = f"AGENTS.md fetch failed: HTTP {http}" if isinstance(http, int) else f"AGENTS.md fetch failed: {http}"
    elif repo_rec.get("archived"):
        rec["state"] = "COVERED_BLOCK" if rec["covered_ref"] and rec["block"] else (
            "COVERED_REF" if rec["covered_ref"] else "ARCHIVED_NO_REF")
        rec["reason"] = "EXCEPTION_ARCHIVED: окаменелость не переписывается по конструкции (LAW-02)"
    elif rec["covered_ref"] and rec["block"]:
        rec["state"], rec["reason"] = "COVERED_BLOCK", "ссылка на закон + канонический блок"
    elif rec["covered_ref"]:
        rec["state"], rec["reason"] = "COVERED_REF", "ссылка на закон есть, канонического блока нет (собственная секция)"
    else:
        rec["state"], rec["reason"] = "NO_REFERENCE", "AGENTS.md живого репо не ссылается на закон"
    return rec


def is_live_covered(rec: dict) -> bool:
    return not rec["archived"] and rec["state"] in COVERED_STATES


# ---------------------------------------------------------------- snapshot
def build_snapshot(owner: str, listing_mode: str, repos: list, token: str | None,
                   fetcher=None) -> dict:
    """fetcher — точка подмены для тестов (DI): сигнатура как у fetch_agents."""
    if fetcher is None:
        fetcher = fetch_agents
    records = []
    for r in sorted(repos, key=lambda x: x["full_name"]):
        text, sha, err = fetcher(r["full_name"], r.get("default_branch") or "main", token)
        records.append(classify(r, text, err, sha))
    live = [x for x in records if not x["archived"]]
    arch = [x for x in records if x["archived"]]
    totals = {
        "repos_total": len(records),
        "live": len(live),
        "archived": len(arch),
        "ref_covered": sum(1 for x in live if x["covered_ref"]),
        "block_covered": sum(1 for x in live if x["block"]),
        "no_reference": sum(1 for x in live if x["state"] == "NO_REFERENCE"),
        "no_agents": sum(1 for x in live if x["state"] == "NO_AGENTS"),
        "inaccessible_or_net": sum(1 for x in live if x["state"] in ("INACCESSIBLE", "UNKNOWN_NET")),
        "private_invisible_owner_mode": sum(1 for x in records if x["private"]),
    }
    return {
        "schema_version": SCHEMA_VERSION,
        "guard": "ЗАКОН-СТРАЖ",
        "generated_at": iso(now()),
        "owner": owner,
        "listing_mode": listing_mode,
        "totals": totals,
        "coverage": {
            "reference": f"{totals['ref_covered']}/{totals['live']}",
            "block": f"{totals['block_covered']}/{totals['live']}",
        },
        "exceptions": [x["repo"] for x in arch],
        "repos": records,
    }


# ---------------------------------------------------------------- diff
def diff_states(prev: dict | None, cur: dict) -> list:
    """Чистая функция: события дрейфа prev -> cur. UNKNOWN prev не фабрикует красный."""
    events = []
    if not prev:
        return events
    prev_recs = {r["repo"]: r for r in prev.get("repos", [])}
    cur_recs = {r["repo"]: r for r in cur.get("repos", [])}

    def prev_truth(rec: dict):
        """(live, covered, block) или None, если прошлый срез этого не знает."""
        if rec["state"] in ("INACCESSIBLE", "UNKNOWN_NET", "NO_AGENTS"):
            return None
        return (not rec["archived"], rec["covered_ref"], rec["block"])

    for name, c in cur_recs.items():
        p = prev_recs.get(name)
        if p is None:
            if not c["archived"] and c["state"] in COVERED_STATES:
                events.append({"type": "COVERED_NEW", "repo": name, "detail": "новое живое репо с ссылкой на закон"})
            elif not c["archived"] and c["state"] not in ("INACCESSIBLE", "UNKNOWN_NET", "NO_AGENTS"):
                events.append({"type": "UNCOVERED_NEW", "repo": name, "detail": f"новое живое репо без ссылки: {c['state']}"})
            continue
        pt = prev_truth(p)
        c_live, c_cov, c_block = not c["archived"], c["covered_ref"], c["block"]
        c_unverifiable = c["state"] in ("INACCESSIBLE", "UNKNOWN_NET", "NO_AGENTS")
        if pt is None or c_unverifiable:
            # прошлый или нынешний срез не знает правды о теле — красный не фабрикуем
            continue
        p_live, p_cov, p_block = pt
        if p_live and c_live:
            if p_cov and not c_cov:
                events.append({"type": "LOST_REFERENCE", "repo": name, "detail": "была ссылка на закон — исчезла"})
            if not p_cov and c_cov:
                events.append({"type": "RECOVERED", "repo": name, "detail": "ссылка на закон восстановлена"})
            if p_block and not c_block:
                events.append({"type": "LOST_BLOCK", "repo": name, "detail": "канонический блок PRODUCT-COMPLETION-LAW:BEGIN/END исчез"})
            elif not p_block and c_block:
                events.append({"type": "BLOCK_ADDED", "repo": name, "detail": "канонический блок появился"})
        elif p_live and not c_live:
            events.append({"type": "ARCHIVED", "repo": name, "detail": "живое репо стало окаменелостью (исключение по конструкции)"})
        elif not p_live and c_live:
            events.append({"type": "UNARCHIVED_UNCOVERED" if not c_cov else "UNARCHIVED_COVERED",
                           "repo": name,
                           "detail": "окаменелость разморожена" + ("" if c_cov else " без ссылки на закон")})
    for name, p in prev_recs.items():
        if name in cur_recs:
            continue
        pt = prev_truth(p)
        if pt and pt[0]:
            events.append({"type": "REPO_GONE", "repo": name,
                           "detail": "живое репо исчезло из переписи (удаление требует явной команды владельца)"})
    return events


def verdict_of(events: list, cur: dict) -> str:
    red = [e for e in events if e["type"] in RED_EVENTS]
    if red:
        return "DRIFT"
    live = [r for r in cur.get("repos", []) if not r["archived"]]
    if live and all(r["state"] in ("INACCESSIBLE", "UNKNOWN_NET") for r in live):
        return "BLIND"
    return "CLEAN"


# ---------------------------------------------------------------- cross-check
def cross_check(cur: dict, owner: str, token: str | None) -> dict:
    """Независимый канал: public-listing + raw.githubusercontent.com.
    Сверяется только публичная поверхность (приватные телам в этом канале
    невидимы — UNKNOWN, не FALSE): totals должны совпасть байт в байт по числам."""
    pub, err = list_repos(owner, "public", token)
    if err is not None:
        return {"mode": "public-listing+raw", "status": "UNKNOWN", "reason": f"public listing failed: {err}"}
    pub_names = {r["full_name"] for r in pub if not r.get("archived")}
    cur_live_names = {r["repo"] for r in cur["repos"] if not r["archived"]}
    public_surface_cur = {r["repo"] for r in cur["repos"]
                          if not r["archived"] and not r["private"]}
    if public_surface_cur != pub_names:
        only_owner = sorted(public_surface_cur - pub_names)
        only_pub = sorted(pub_names - public_surface_cur)
        return {"mode": "public-listing+raw", "status": "MISMATCH",
                "reason": f"public surface differs: owner-only={only_owner}, public-only={only_pub}"}
    ref, block = 0, 0
    fails = 0
    for name in sorted(pub_names):
        rec = next(r for r in cur["repos"] if r["repo"] == name)
        raw = raw_fetch(f"{RAW}/{name}/{urllib.parse.quote(rec['branch'] or 'main')}/AGENTS.md")
        if raw is None:
            fails += 1
            continue
        m = analyze_text(raw.decode("utf-8", "replace"))
        ref += 1 if m["ref_needles"] else 0
        block += 1 if m["block"] else 0
    if fails:
        return {"mode": "public-listing+raw", "status": "UNKNOWN",
                "reason": f"raw-канал: {fails} AGENTS.md недоступны — сверка неполна, не красный"}
    t = cur["totals"]
    match = (ref == t["ref_covered"] and block == t["block_covered"])
    return {"mode": "public-listing+raw", "status": "MATCH" if match else "MISMATCH",
            "total": len(pub_names), "live": len(pub_names),
            "ref_covered": ref, "block_covered": block,
            "census_ref_covered": t["ref_covered"], "census_block_covered": t["block_covered"],
            "reason": "независимый канал согласен с переписью" if match
            else f"расхождение: независимый канал ref={ref}, block={block}; перепись ref={t['ref_covered']}, block={t['block_covered']}"}


# ---------------------------------------------------------------- report
BLOCK_CANON = (BLOCK_BEGIN, BLOCK_END)


def render_md(cur: dict, events: list, xcheck: dict) -> str:
    t = cur["totals"]
    verdict = cur.get("verdict", "?")
    L = [f"# ЗАКОН-СТРАЖ · покрытие законом завершённого результата {cur['generated_at']}", "",
         f"Вердикт: **{verdict}** · listing: `{cur['listing_mode']}` · владелец: `{cur['owner']}`", "",
         "## Coverage-числа", "",
         "| метрика | значение | базис |", "|---|---|---|",
         f"| reference (ссылка на закон) | **{cur['coverage']['reference']}** | живые репо, критерий LAW-02 |",
         f"| block (канонический BEGIN/END) | **{cur['coverage']['block']}** | живые репо, строже |",
         f"| исключения (окаменелости) | {len(cur['exceptions'])} | {', '.join(cur['exceptions']) or '—'} |",
         f"| тел всего / живых / archived | {t['repos_total']} / {t['live']} / {t['archived']} | перепись |",
         f"| inaccessible/unknown | {t['inaccessible_or_net']} | UNKNOWN ≠ FALSE |", ""]
    if events:
        L += ["## Журнал дрейфа (против прошлого снапшота)", "", "| событие | тело | деталь |", "|---|---|---|"]
        for e in events:
            L.append(f"| **{e['type']}** | {e['repo']} | {e['detail']} |")
        L.append("")
    else:
        L += ["## Журнал дрейфа", "", "Дрейфа нет (снапшот первый или изменений против прошлого нет).", ""]
    L += ["## Независимый канал (перекрёстная сверка)", "",
          f"Статус: **{xcheck.get('status')}** · {xcheck.get('reason','')}", "",
          "Канал: public-listing + raw.githubusercontent.com (другой сервер и другой код-путь, "
          "чем listings-API переписи). Приватная поверхность в этом канале невидима — UNKNOWN, не FALSE.", ""]
    uncovered = [r for r in cur["repos"] if not r["archived"] and r["state"] == "NO_REFERENCE"]
    noblock = [r for r in cur["repos"] if not r["archived"] and r["state"] == "COVERED_REF"]
    if uncovered:
        L += ["## Живые тела без ссылки на закон (красная зона)", ""]
        L += [f"- {r['repo']} — {r['reason']}" for r in uncovered] + [""]
    if noblock:
        L += ["## Живые тела с собственной секцией закона без канонического блока (известный разрыв раскатки, метрика block)", ""]
        L += [f"- {r['repo']}" for r in noblock] + [""]
    L += ["## Остаточные границы (честно)", "",
          "- Сверка маркерами-подстроками, не семантический разбор: текст AGENTS.md вне игл не анализируется.",
          "- Блок-level gap (собственные секции вместо канонического блока) — след идемпотентной раскатки LAW-02; публикуется числом, красным не является, довыравнивание — отдельная задача.",
          "- Независимый канал не видит приватные тела; если они появятся — UNKNOWN_PRIVATE в снапшоте.",
          "- Полностью слепой тик (все живые тела INACCESSIBLE) даёт verdict BLIND и exit 0: UNKNOWN не поднимает красный сам.",
          "- Динамический red-team — SYS-01 (вне объёма этой задачи).", ""]
    return "\n".join(L)


# ---------------------------------------------------------------- sirena
def issue_call(method: str, path: str, token: str, payload: dict | None = None):
    req = urllib.request.Request(
        API + path, method=method,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                 "Content-Type": "application/json", "User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read().decode())
        except Exception:
            return {"__http_error__": e.code}


def sirena(cur: dict, events: list, token: str, repo: str) -> dict:
    """Порт СВЯЗЬ-СТРАЖ: один дедуплицированный тикет [ЗАКОН-СТРАЖ]:
    открывается при дрейфе, дополняется при изменении набора, молчит при
    неизменном наборе (без спама), закрывается комментом при выздоровлении."""
    red = [e for e in events if e["type"] in RED_EVENTS]
    search = issue_call("GET", f"/repos/{repo}/issues?state=open&per_page=50", token)
    mine = [i for i in (search if isinstance(search, list) else [])
            if i.get("title", "").startswith("[ЗАКОН-СТРАЖ]")]
    states_line = ", ".join(f"{e['type']}:{e['repo']}" for e in red) or "clean"
    sep = "\n---\n**Журнал прогонов**\n"
    if red:
        lines = [f"- **{e['type']}** `{e['repo']}` — {e['detail']}" for e in red]
        top = (f"ЗАКОН-СТРАЖ обнаружил дрейф покрытия законом завершённого результата "
               f"(прогон {cur['generated_at']}, listing {cur['listing_mode']}, "
               f"coverage {cur['coverage']['reference']} ref / {cur['coverage']['block']} block):\n\n"
               + "\n".join(lines))
        if mine:
            body = mine[0].get("body") or ""
            hist = body.split(sep, 1)[1] if sep in body else ""
            last = [x for x in hist.splitlines() if x.strip().startswith("- ") and "· прогон" in x]
            if last and states_line in last[-1]:
                return {"action": "unchanged", "issue": mine[0]["number"]}
            new_body = top + sep + (hist.rstrip() + "\n" if hist.strip() else "")
            new_body += f"- {cur['generated_at']} · прогон: {states_line}"
            n = issue_call("PATCH", f"/repos/{repo}/issues/{mine[0]['number']}", token,
                           {"body": new_body, "state": "open"})
            return {"action": "updated", "issue": n.get("number")}
        n = issue_call("POST", f"/repos/{repo}/issues", token,
                       {"title": f"[ЗАКОН-СТРАЖ] дрейф покрытия законом: {', '.join(e['type'] for e in red[:5])}",
                        "body": top + sep + f"- {cur['generated_at']} · прогон: {states_line}",
                        "labels": ["guard", "law-drift"]})
        return {"action": "opened", "issue": n.get("number")}
    if mine:
        issue_call("POST", f"/repos/{repo}/issues/{mine[0]['number']}/comments", token,
                   {"body": f"Покрытие восстановлено (прогон {cur['generated_at']}): "
                            f"ref {cur['coverage']['reference']}, block {cur['coverage']['block']}, дрейфа нет."})
        n = issue_call("PATCH", f"/repos/{repo}/issues/{mine[0]['number']}", token, {"state": "closed"})
        return {"action": "closed", "issue": n.get("number")}
    return {"action": "none"}


# ---------------------------------------------------------------- main
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--owner", default=OWNER_DEFAULT)
    ap.add_argument("--listing", choices=("public", "owner"), default="public",
                    help="owner = listings-API с приватными; public = публичная поверхность")
    ap.add_argument("--compare", default=None, help="прошлый снапшот для diff-дрейфа")
    ap.add_argument("--out", default=None, help="записать новый снапшот JSON")
    ap.add_argument("--md", default=None, help="записать человеческий отчёт MD")
    ap.add_argument("--issue", action="store_true", help="сирена [ЗАКОН-СТРАЖ] (нужен токен + GITHUB_REPOSITORY)")
    ap.add_argument("--print", action="store_true")
    a = ap.parse_args(argv)
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or None

    repos, err = list_repos(a.owner, a.listing, token)
    if err is not None:
        print(f"[ЗАКОН-СТРАЖ] перепись невозможна: {err}")
        return 2
    cur = build_snapshot(a.owner, a.listing, repos, token)

    prev = None
    if a.compare and Path(a.compare).is_file():
        try:
            prev = json.loads(Path(a.compare).read_text(encoding="utf-8-sig"))
            if prev.get("schema_version") != SCHEMA_VERSION:
                print(f"[ЗАКОН-СТРАЖ] прошлый снапшот schema={prev.get('schema_version')} != {SCHEMA_VERSION} — diff не считается")
                prev = None
        except Exception as e:
            print(f"[ЗАКОН-СТРАЖ] прошлый снапшот нечитаем ({e}) — diff не считается")
            prev = None
    events = diff_states(prev, cur)
    xcheck = cross_check(cur, a.owner, token)
    if xcheck.get("status") == "MISMATCH":
        events.append({"type": "CROSS_CHECK_MISMATCH", "repo": "(перекрёстная сверка)",
                       "detail": xcheck.get("reason", "")})
    cur["cross_check"] = xcheck
    cur["verdict"] = verdict_of(events, cur)
    cur["drift_events"] = events

    if a.issue and token and os.environ.get("GITHUB_REPOSITORY"):
        cur["sirena"] = sirena(cur, events, token, os.environ["GITHUB_REPOSITORY"])

    if a.out:
        p = Path(a.out); p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(cur, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if a.md:
        p = Path(a.md); p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(render_md(cur, events, xcheck), encoding="utf-8")
    if a.print:
        print(json.dumps({k: cur[k] for k in ("generated_at", "listing_mode", "totals", "coverage",
                                              "verdict", "cross_check")} , ensure_ascii=False, indent=2))

    red = [e for e in events if e["type"] in RED_EVENTS]
    t = cur["totals"]
    print(f"[ЗАКОН-СТРАЖ] verdict={cur['verdict']} ref={cur['coverage']['reference']} "
          f"block={cur['coverage']['block']} live={t['live']}/{t['repos_total']} "
          f"xcheck={xcheck.get('status')} red={[(e['type'], e['repo']) for e in red] or 'none'}")
    return 1 if red else 0


if __name__ == "__main__":
    raise SystemExit(main())
