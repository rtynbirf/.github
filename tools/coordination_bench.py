#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""КООРДИНАЦИОННЫЙ ЗАМЕР ФЛОТА — домашний Silo-Bench (issue #83).

Разрыв: флот чувствовал координационную стену (гонки pentad, ретраи
A-HUSH, «тревога однажды»), но не измерял её. Прибор сводит два
собственных источника истины:

  1) публичная лента событий аккаунта /users/rtynbirf/events/public
     — дайджесты {t: тип, r: репо, ts: время, a: действие};
  2) criterion_ledger.jsonl — принятые критерием вердикты (цепь, Ст. 5).

Главная метрика — coordination_actions_per_verdict: сколько
координационных действий приходится на один принятый вердикт.

Калибровка по сырой ленте (2026-12-31, проверено перед публикацией):
  - слияние PR = PullRequestEvent с action="merged" (НЕ closed+merged:
    поле pull_request.merged в этой ленте не отдаётся);
  - PushEvent- payload не содержит size/commits — число коммитов в пуше
    из ленты UNKNOWN, замер считает события, не коммиты.

Границы честности (в отчёте обязательно): лента отдаёт ≤300 последних
событий (~90 дней удержания) — замер ограничен выборкой; ретраи внутри
workflow в ленте не видны; метрика — индикатор, не приговор.

Запуск:
  GH_TOKEN=... python3 tools/coordination_bench.py --live \
      [--pages 3] --ledger criterion_ledger.jsonl \
      --out law/coordination/latest.json --report law/coordination/REPORT.md \
      [--compare-with prev.json]
  python3 tools/coordination_bench.py --snapshot latest.json --report …  # пересчёт из дайджестов
  python3 tools/coordination_bench.py --selftest

Токен — только из окружения (АКСИОМА 4).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = "COORD-BENCH-1"
GITHUB_API = "https://api.github.com"

COORD_TYPES = {
    "IssueCommentEvent", "IssuesEvent", "PullRequestEvent",
    "PullRequestReviewEvent", "PullRequestReviewCommentEvent",
    "DiscussionEvent",
}
PROD_TYPES = {"PushEvent", "CreateEvent", "ReleaseEvent"}


class ApiError(Exception):
    pass


def digest_event(ev: dict) -> dict:
    """Событие ленты -> компактный дайджест (источник воспроизводимости)."""
    payload = ev.get("payload") or {}
    return {
        "t": ev.get("type"),
        "r": (ev.get("repo") or {}).get("name"),
        "ts": ev.get("created_at"),
        "a": payload.get("action"),
    }


def fetch_events(pages: int = 3, token: str | None = None) -> list:
    """Живая лента: ≤ pages×100 последних публичных событий, новые сверху."""
    token = token or os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    events: list = []
    for page in range(1, max(1, pages) + 1):
        url = f"{GITHUB_API}/users/rtynbirf/events/public?per_page=100&page={page}"
        req = urllib.request.Request(url, headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "coordination-bench",
        })
        if token:
            req.add_header("Authorization", f"Bearer {token}")
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                batch = json.loads(r.read().decode("utf-8"))
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, OSError) as e:
            raise ApiError(f"лента недоступна (страница {page}): {e}") from e
        if not batch:
            break
        events.extend(batch)
        if len(batch) < 100:
            break
    return events


def read_ledger_verdicts(path) -> list:
    """ts-метки вердиктов из журнала критерия (utf-8-sig: урок A-82)."""
    p = Path(path)
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip():
            continue
        try:
            e = json.loads(line)
        except json.JSONDecodeError:
            continue
        ts = e.get("ts")
        if ts:
            out.append(ts)
    return out


def aggregate(digests: list, ledger_ts: list | None = None) -> dict:
    """Чистая функция: дайджесты + вердикты -> агрегаты. Без сети."""
    if not digests:
        return {
            "window": None, "events_fetched": 0, "by_type": {},
            "coordination_events": 0, "production_events": 0,
            "coordination_to_production": None, "comments": 0,
            "pushes": 0, "merged_prs": 0, "distinct_repos": 0,
            "verdicts_in_window": 0, "coordination_actions_per_verdict": None,
        }
    ts_all = [d["ts"] for d in digests if d.get("ts")]
    lo, hi = min(ts_all), max(ts_all)
    by_type = Counter(d["t"] for d in digests)
    coord = sum(n for t, n in by_type.items() if t in COORD_TYPES)
    prod = sum(n for t, n in by_type.items() if t in PROD_TYPES)
    # Калибровка по сырой ленте: слияние = action="merged".
    merged = sum(1 for d in digests
                 if d["t"] == "PullRequestEvent" and d.get("a") == "merged")
    verdicts = sum(1 for ts in (ledger_ts or []) if lo <= ts <= hi)
    return {
        "window": {"from": lo, "to": hi},
        "events_fetched": len(digests),
        "by_type": dict(sorted(by_type.items(), key=lambda kv: -kv[1])),
        "coordination_events": coord,
        "production_events": prod,
        "coordination_to_production": round(coord / prod, 3) if prod else None,
        "comments": by_type.get("IssueCommentEvent", 0),
        "pushes": by_type.get("PushEvent", 0),
        "merged_prs": merged,
        "distinct_repos": len({d["r"] for d in digests if d.get("r")}),
        "verdicts_in_window": verdicts,
        "coordination_actions_per_verdict": round(coord / verdicts, 2) if verdicts else None,
    }


DELTA_FIELDS = (
    "events_fetched", "coordination_events", "production_events",
    "comments", "pushes", "merged_prs",
    "distinct_repos", "verdicts_in_window",
)
RATIO_FIELDS = ("coordination_to_production", "coordination_actions_per_verdict")


def compare(old: dict, new: dict) -> dict:
    """Дельты предыдущий -> текущий; None-поля переносятся как есть."""
    deltas = {}
    for f in DELTA_FIELDS:
        deltas[f] = new.get(f, 0) - (old.get(f) or 0)
    for f in RATIO_FIELDS:
        o, n = old.get(f), new.get(f)
        deltas[f] = None if (o is None or n is None) else round(n - o, 3)
    return deltas


def render_md(meta: dict, agg: dict, deltas: dict | None = None) -> str:
    w = agg.get("window") or {}
    fmt_ratio = lambda v: "—" if v is None else v  # noqa: E731
    lines = [
        "# КООРДИНАЦИОННЫЙ ЗАМЕР ФЛОТА · Silo-Bench дома",
        "",
        f"- Схема: `{SCHEMA}` · снят: {meta['fetched_at']} · источник: `{meta['source']}`",
        f"- Окно: **{w.get('from', '—')} … {w.get('to', '—')}** · событий в выборке: {agg['events_fetched']}",
        "",
        "| Метрика | Значение |",
        "|---|---:|",
        f"| Координационные события (комментарии, PR, issues, ревью) | {agg['coordination_events']} |",
        f"| Production-события (push, create, release) | {agg['production_events']} |",
        f"| Отношение координация : production | {fmt_ratio(agg['coordination_to_production'])} |",
        f"| Комментарии | {agg['comments']} |",
        f"| Пуши (лента не отдаёт размер — коммиты UNKNOWN) | {agg['pushes']} |",
        f"| Слитые PR (в окне) | {agg['merged_prs']} |",
        f"| Различных репо в выборке | {agg['distinct_repos']} |",
        f"| Принятых вердиктов критерия (в окне) | {agg['verdicts_in_window']} |",
        f"| **Координационных действий на вердикт** | **{fmt_ratio(agg['coordination_actions_per_verdict'])}** |",
        "",
        "События по типам: "
        + (", ".join(f"`{t}`={n}" for t, n in agg["by_type"].items()) or "—"),
        "",
    ]
    if deltas is not None:
        lines += [
            "## Сверка с предыдущим снимком",
            "",
            "| Метрика | Δ |",
            "|---|---:|",
        ]
        label = {
            "events_fetched": "событий в выборке",
            "coordination_events": "координационных",
            "production_events": "production",
            "comments": "комментариев",
            "pushes": "пушей",
            "merged_prs": "слитых PR",
            "distinct_repos": "репо",
            "verdicts_in_window": "вердиктов",
            "coordination_to_production": "координация:production",
            "coordination_actions_per_verdict": "действий на вердикт",
        }
        for f in DELTA_FIELDS + RATIO_FIELDS:
            v = deltas.get(f)
            fmt = "—" if v is None else (f"{v:+}" if isinstance(v, (int, float)) else v)
            lines.append(f"| {label[f]} | {fmt} |")
        lines.append("")
    lines += [
        "## Границы честности",
        "",
        "- **OBSERVED**: только публичная лента (≤300 последних событий, удержание ~90 дней) — ограниченная выборка, не вся активность флота.",
        "- **UNKNOWN**: ретраи внутри workflow, приватные действия, локальные прогоны, число коммитов в пуше (лента не отдаёт size/commits) — не видны и не домысливаются.",
        "- Метрика — индикатор тренда дома, не приговор и не KPI для «оптимизации занятости» (мандат п.7).",
        "- Воспроизведение: `python3 tools/coordination_bench.py --snapshot law/coordination/latest.json --report -` (агрегаты пересчитываются из дайджестов снимка без сети).",
        "",
    ]
    return "\n".join(lines)


def make_snapshot(events: list, ledger_ts: list) -> dict:
    digests = [digest_event(e) for e in events]
    agg = aggregate(digests, ledger_ts)
    return {
        "schema": SCHEMA,
        "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "users/rtynbirf/events/public",
        "aggregates": agg,
        "digests": digests,
    }


def _load_snapshot(path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def _write(path, text) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(text, encoding="utf-8")


def _selftest() -> int:
    import tempfile
    ok = True

    def check(name, cond):
        nonlocal ok
        print(("PASS  " if cond else "FAIL  ") + name)
        ok = ok and cond

    ev = lambda t, ts, repo="r/x", action=None: {
        "type": t, "created_at": ts, "repo": {"name": repo},
        "payload": ({"action": action} if action else {})}

    events = [
        ev("IssueCommentEvent", "2026-12-30T10:00:00Z", "r/a"),
        ev("IssueCommentEvent", "2026-12-30T11:00:00Z", "r/a"),
        ev("PullRequestEvent", "2026-12-30T12:00:00Z", "r/a", action="merged"),
        ev("PullRequestEvent", "2026-12-30T13:00:00Z", "r/b", action="closed"),
        ev("PushEvent", "2026-12-31T09:00:00Z", "r/b"),
        ev("CreateEvent", "2026-12-31T10:00:00Z", "r/c"),
        ev("WatchEvent", "2026-12-31T11:00:00Z", "r/c"),
    ]
    with tempfile.TemporaryDirectory() as td:
        led = Path(td) / "l.jsonl"
        led.write_text(
            json.dumps({"ts": "2026-12-30T10:30:00Z", "verdict": "PASS"}) + "\n"
            + json.dumps({"ts": "2026-12-31T08:00:00Z", "verdict": "PASS"}) + "\n"
            + json.dumps({"ts": "2026-12-01T00:00:00Z", "verdict": "PASS"}) + "\n",
            encoding="utf-8")
        snap = make_snapshot(events, read_ledger_verdicts(led))
        a = snap["aggregates"]
        check("окно = min…max ts", a["window"] == {"from": "2026-12-30T10:00:00Z",
                                                   "to": "2026-12-31T11:00:00Z"})
        check("координационные = 4 (2 комментария + 2 PR)",
              a["coordination_events"] == 4)
        check("production = 2 (push + create)", a["production_events"] == 2)
        check("отношение 2.0", a["coordination_to_production"] == 2.0)
        check("слитых PR = 1 (action=merged; closed не считается)",
              a["merged_prs"] == 1)
        check("репо = 3", a["distinct_repos"] == 3)
        check("вердиктов в окне = 2 (третий вне окна)", a["verdicts_in_window"] == 2)
        check("главная метрика = 2.0 (4/2)",
              a["coordination_actions_per_verdict"] == 2.0)
        recomputed = aggregate(snap["digests"], read_ledger_verdicts(led))
        check("агрегаты воспроизводимы из дайджестов", recomputed == a)
        d = compare(a, dict(a, comments=a["comments"] + 3,
                            coordination_actions_per_verdict=None))
        check("дельта комментариев +3", d["comments"] == 3)
        check("дельта None-метрики = None",
              d["coordination_actions_per_verdict"] is None)
        md = render_md(snap, a, None)
        check("отчёт содержит главную метрику", "**2.0**" in md)
        check("отчёт содержит границы честности",
              "OBSERVED" in md and "UNKNOWN" in md)
        empty = aggregate([], [])
        check("пустая выборка: нули, метрики None",
              empty["events_fetched"] == 0
              and empty["coordination_actions_per_verdict"] is None)
    print("САМОТЕСТ: " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def main(argv: list) -> int:
    p = argparse.ArgumentParser(description="Координационный замер флота (Silo-Bench)")
    p.add_argument("--live", action="store_true", help="живая лента -> снимок")
    p.add_argument("--pages", type=int, default=3)
    p.add_argument("--ledger", default="criterion_ledger.jsonl")
    p.add_argument("--snapshot", help="существующий снимок: пересчёт агрегатов из дайджестов")
    p.add_argument("--out", help="куда записать снимок (JSON)")
    p.add_argument("--report", help="куда записать отчёт (MD; '-' = stdout)")
    p.add_argument("--compare-with", dest="compare_with",
                   help="предыдущий снимок для дельт в отчёте")
    p.add_argument("--selftest", action="store_true")
    args = p.parse_args(argv)

    if args.selftest:
        return _selftest()

    deltas = None
    if args.snapshot:
        snap = _load_snapshot(args.snapshot)
        snap["aggregates"] = aggregate(snap["digests"],
                                       read_ledger_verdicts(args.ledger))
    elif args.live:
        try:
            events = fetch_events(args.pages)
        except ApiError as e:
            print(f"FAIL: {e}", file=sys.stderr)
            return 1
        snap = make_snapshot(events, read_ledger_verdicts(args.ledger))
    else:
        p.print_help()
        return 2

    if args.compare_with:
        prev = _load_snapshot(args.compare_with).get("aggregates", {})
        deltas = compare(prev, snap["aggregates"])

    if args.out:
        _write(args.out, json.dumps(snap, ensure_ascii=False, indent=1) + "\n")
    if args.report:
        md = render_md(snap, snap["aggregates"], deltas)
        if args.report == "-":
            print(md)
        else:
            _write(args.report, md)
    if not args.out and not args.report:
        print(json.dumps(snap["aggregates"], ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
