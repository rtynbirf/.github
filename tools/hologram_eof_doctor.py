#!/usr/bin/env python3
"""ГОЛОГРАММА-ДОКТОР · eof-страж осколков hologram.json (автомат дома).

Вскрытие волной 49 (2026-12-15, байтово): генератор вне GitHub-контура льёт
осколки hologram.json в тела аккаунта БЕЗ завершающего байта \\n (хвост 0x7d).
CI тел с pre-commit end-of-file-fixer честно краснеет на каждом таком пуше.

Лекарство (класс, не симптом): каждый тик — обход всех тел аккаунта, каждому
осколку без \\n добавить ровно один байт \\n (contents API, честный blob-sha).
Осколок уже с \\n — НЕ трогается (никаких пустых коммитов).
Файла нет — пропуск, не ошибка (честный отчёт).

Токен: env GH_TOKEN (секрет ACCOUNT_TOKEN дома). Порядок честности:
  1) аутентифицированный срез /user/repos; 401/403 → честный fallback на
     анонимный публичный срез /users/OWNER/repos (token_mode в отчёте);
  2) лечение требует записи: под отклонённым/пустым токеном оно невозможно —
     каждый отказ ложится в fails отчёта (никаких молчаливых «зелёных»);
  3) отчёт пишется ВСЕГДА (и при крэше — поле crash); exit 1 только при
     честном крэше (транспорт), чтобы пломба никогда не падала pathspec'ом.
Отчёт: reports/hologram-eof-doctor-latest.json (пломбу коммитит workflow).
"""
import base64, json, os, sys, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import Counter
from datetime import datetime, timezone

API = "https://api.github.com"
OWNER = "rtynbirf"
MSG = "ГОЛОГРАММА-ДОКТОР: eof-фикс осколка — добавлен завершающий \\n (автомат дома)"
REPORT = "reports/hologram-eof-doctor-latest.json"
WORKERS = 6

TOKEN = os.environ.get("GH_TOKEN", "").strip()
TOKEN_MODE = ["аноним (GH_TOKEN пуст)"]

def api(path, method="GET", data=None):
    body = json.dumps(data).encode() if data else None
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "hologram-eof-doctor",
        "Content-Type": "application/json",
    }
    if TOKEN:  # шрам 19:48Z: пустой заголовок Authorization = 401 вместо анонимного режима
        headers["Authorization"] = f"token {TOKEN}"
    req = urllib.request.Request(f"{API}{path}", data=body, method=method, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = r.read()
        return json.loads(raw) if raw else {}

def raw_get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "hologram-eof-doctor"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read()

def _paged(path):
    out, page = [], 1
    while True:
        chunk = api(f"{path}{'&' if '?' in path else '?'}per_page=100&page={page}")
        out.extend(chunk)
        if len(chunk) < 100:
            break
        page += 1
    return out

def list_repos():
    """Аутентифицированный срез → честный анонимный fallback при 401/403."""
    if TOKEN:
        try:
            repos = _paged("/user/repos?type=owner&sort=pushed")
            TOKEN_MODE[0] = "ACCOUNT_TOKEN (аутентифицированный срез)"
            return [r["name"] for r in repos]
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                TOKEN_MODE[0] = f"аноним (ACCOUNT_TOKEN отклонён: HTTP {e.code})"
            else:
                raise
    repos = _paged(f"/users/{OWNER}/repos?sort=pushed")
    if not TOKEN:
        TOKEN_MODE[0] = "аноним (GH_TOKEN пуст)"
    return [r["name"] for r in repos]

def inspect(name):
    """(name, состояние, размер) — ok|no_eol|absent|err_*"""
    url = f"https://raw.githubusercontent.com/{OWNER}/{name}/main/hologram.json"
    try:
        d = raw_get(url)
        return (name, "no_eol" if not d.endswith(b"\n") else "ok", len(d))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return (name, "absent", 0)
        return (name, f"err_{e.code}", 0)
    except Exception:
        return (name, "err_net", 0)

def heal(name):
    path = f"/repos/{OWNER}/{name}/contents/hologram.json"
    for attempt in range(3):
        try:
            f = api(path + "?ref=main")
            raw = base64.b64decode(f["content"])
            if raw.endswith(b"\n"):
                return (name, "already_ok", len(raw), "")
            put = api(path, method="PUT", data={
                "message": MSG,
                "content": base64.b64encode(raw + b"\n").decode(),
                "sha": f["sha"],
            })
            return (name, "fixed", len(raw) + 1, put.get("commit", {}).get("sha", "?")[:12])
        except urllib.error.HTTPError as e:
            if e.code in (409, 422) and attempt < 2:
                import time; time.sleep(2 + attempt * 3)  # гонка перезаписи — перечитать
                continue
            return (name, f"fail_{e.code}", 0, str(e)[:60])
        except Exception as e:
            if attempt < 2:
                import time; time.sleep(2)
                continue
            return (name, "fail_net", 0, str(e)[:60])
    return (name, "fail_retry", 0, "")

def main():
    report = {
        "guard": "ГОЛОГРАММА-ДОКТОР",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "token_mode": TOKEN_MODE[0],
        "law": "класс, не симптом: генератор вне контура — дом самолечится каждый тик",
    }
    try:
        repos = list_repos()
        report["token_mode"] = TOKEN_MODE[0]  # честный режим после пробы аутентификации
        with ThreadPoolExecutor(max_workers=12) as ex:
            inspected = list(ex.map(inspect, repos))
        targets = [n for n, st, _ in inspected if st == "no_eol"]
        healed = []
        if targets and TOKEN:
            with ThreadPoolExecutor(max_workers=WORKERS) as ex:
                healed = list(ex.map(heal, targets))
        elif targets and not TOKEN:
            healed = [(n, "fail_no_token", 0, "лечение требует токена") for n in targets]
        fixed = [r for r in healed if r[1] == "fixed"]
        failed = [r for r in healed if r[1].startswith("fail")]
        cnt = Counter(s for _, s, _ in inspected)
        already = cnt.get("ok", 0) + len([r for r in healed if r[1] == "already_ok"])
        report.update({
            "repos_total": len(repos),
            "shards_present": cnt.get("ok", 0) + cnt.get("no_eol", 0),
            "already_ok": already,
            "fixed_count": len(fixed),
            "fixed_list": [r[0] for r in fixed],
            "absent": [n for n, s, _ in inspected if s == "absent"],
            "fails": [{"repo": r[0], "code": r[1], "err": r[3]} for r in failed],
        })
        print(f"тел {len(repos)} | осколков {report['shards_present']} | уже ок {already} | ЧИНЕНО {len(fixed)} | fail {len(failed)} | нет файла {len(report['absent'])}")
        print("token_mode:", TOKEN_MODE[0])
        if fixed:
            print("чинено:", ", ".join(r[0] for r in fixed[:20]) + ("…" if len(fixed) > 20 else ""))
        for f_ in failed[:10]:
            print(f"  FAIL {f_[0]}: {f_[1]} {f_[3]}")
    except Exception as e:
        report["crash"] = f"{type(e).__name__}: {str(e)[:300]}"
        report["repos_total"] = report.get("repos_total", 0)
        print(f"КРЭШ (честный красный): {report['crash']}", file=sys.stderr)
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    with open(REPORT, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    return 1 if "crash" in report else 0

if __name__ == "__main__":
    sys.exit(main())
