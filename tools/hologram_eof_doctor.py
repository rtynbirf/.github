#!/usr/bin/env python3
"""ГОЛОГРАММА-ДОКТОР · eof-страж осколков hologram.json (автомат дома).

Вскрытие волной 49 (2026-12-15, байтово): генератор вне GitHub-контура льёт
осколки hologram.json в тела аккаунта БЕЗ завершающего байта \\n (хвост 0x7d).
CI тел с pre-commit end-of-file-fixer честно краснеет на каждом таком пуше.

Лекарство (класс, не симптом): каждый тик — обход всех тел аккаунта, каждому
осколку без \\n добавить ровно один байт \\n (contents API, честный blob-sha).
Осколок уже с \\n — НЕ трогается (никаких пустых коммитов).
Файла нет — пропуск, не ошибка (честный отчёт).

Токен: env GH_TOKEN (секрет ACCOUNT_TOKEN дома). Без токена — анонимный
замер публичного среза, лечение невозможно (честно в отчёте, exit 0).
Отчёт: reports/hologram-eof-doctor-latest.json (пломбу коммитит workflow).
"""
import base64, json, os, sys, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed

API = "https://api.github.com"
OWNER = "rtynbirf"
MSG = "ГОЛОГРАММА-ДОКТОР: eof-фикс осколка — добавлен завершающий \\n (автомат дома)"
REPORT = "reports/hologram-eof-doctor-latest.json"
WORKERS = 6

TOKEN = os.environ.get("GH_TOKEN", "")

def api(path, method="GET", data=None):
    body = json.dumps(data).encode() if data else None
    req = urllib.request.Request(f"{API}{path}", data=body, method=method, headers={
        "Authorization": f"token {TOKEN}" if TOKEN else "",
        "Accept": "application/vnd.github+json",
        "User-Agent": "hologram-eof-doctor",
        "Content-Type": "application/json",
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = r.read()
        return json.loads(raw) if raw else {}

def raw_get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "hologram-eof-doctor"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read()

def list_repos():
    out, page = [], 1
    while True:
        chunk = api(f"/users/{OWNER}/repos?per_page=100&page={page}&sort=pushed")
        out.extend(r["name"] for r in chunk)
        if len(chunk) < 100:
            break
        page += 1
    return out

def inspect(name):
    """(name, состояние, размер) — состояние: ok|no_eol|absent|err"""
    url = f"https://raw.githubusercontent.com/{OWNER}/{name}/main/hologram.json"
    try:
        d = raw_get(url)
        return (name, "no_eol" if not d.endswith(b"\n") else "ok", len(d))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return (name, "absent", 0)
        return (name, f"err_{e.code}", 0)
    except Exception as e:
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
    repos = list_repos()
    with ThreadPoolExecutor(max_workers=12) as ex:
        inspected = list(ex.map(inspect, repos))
    targets = [n for n, st, _ in inspected if st == "no_eol"]

    if targets and TOKEN:
        with ThreadPoolExecutor(max_workers=WORKERS) as ex:
            healed = list(ex.map(heal, targets))
    else:
        healed = []

    fixed = [r for r in healed if r[1] == "fixed"]
    failed = [r for r in healed if r[1].startswith("fail")]
    from collections import Counter
    cnt = Counter(s for _, s, _ in inspected)
    already = cnt.get("ok", 0) + len([r for r in healed if r[1] == "already_ok"])
    report = {
        "guard": "ГОЛОГРАММА-ДОКТОР",
        "generated_at": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "token_mode": "ACCOUNT_TOKEN" if TOKEN else "аноним (лечение невозможно)",
        "repos_total": len(repos),
        "shards_present": cnt.get("ok", 0) + cnt.get("no_eol", 0),
        "already_ok": already,
        "fixed_count": len(fixed),
        "fixed_list": [r[0] for r in fixed],
        "absent": [n for n, s, _ in inspected if s == "absent"],
        "fails": [{"repo": r[0], "code": r[1], "err": r[3]} for r in failed],
        "law": "класс, не симптом: генератор вне контура — дом самолечится каждый тик",
    }
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    with open(REPORT, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
        fh.write("\n")

    print(f"тел {len(repos)} | осколков {report['shards_present']} | уже ок {report['already_ok']} | ЧИНЕНО {len(fixed)} | fail {len(failed)} | нет файла {len(report['absent'])}")
    if fixed:
        print("чинено:", ", ".join(r[0] for r in fixed[:20]) + ("…" if len(fixed) > 20 else ""))
    for f_ in failed:
        print(f"  FAIL {f_[0]}: {f_[1]} {f_[3]}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
