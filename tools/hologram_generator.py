#!/usr/bin/env python3
"""ГОЛОГРАММА-ГЕНЕРАТОР · волна 50: ковка осколков hologram.json внутри дома.

История диагноза: генератор жил вне GitHub-контура и лил осколки в тела БЕЗ
завершающего \\n (eof-дефект, вскрыт волной 49 байтово: хвост 0x7d); CI тел с
pre-commit end-of-file-fixer честно краснел на каждом таком пуше. Доктор 49.2
компенсирует за ≤30 мин, но источник болезни извне дома неизлечим. Лечение
корня (волна 50): генератор переехал В ДОМ — заливка родная, осколок
рождается сразу с \\n.

Законы ковки:
  1) штатный код дома, без копий: hologram.py и seed universe.json берутся
     из rtynbirf/hologram (contents API; blob-sha ложится в отчёт);
  2) осколок рождается с \\n: байты = json(indent=1) + "\\n";
  3) никаких пустых коммитов: git blob-sha сверяется ДО PUT — уже целые
     не трогаются; у нового тела осколок рождается (крещение);
  4) такт экономится: gate — корень и носители не изменились и прошлый
     прогон был без провалов → полный обход не делается (core 4406/5000);
  5) честность: token_mode, fails, crash — в отчёте всегда; красный выход
     только по честному крэшу или провалам заливки.

Вселенная: публичный срез /users/OWNER (канон hologram.py), токен лишь
снимает лимит — приватные имена в публичные осколки не попадают.
Отчёт: reports/hologram-generator-latest.json (пломбу коммитит workflow).
"""
import base64, hashlib, json, os, sys, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone

API = "https://api.github.com"
OWNER = "rtynbirf"
CANON_REPO = "hologram"   # штатный код дома: rtynbirf/hologram
R = 3                     # rendezvous-избыточность слоя 1.2 (канон)
REPORT = "reports/hologram-generator-latest.json"
WAVE = "волна 50"
WORKERS = 6
TMP = "/tmp/holo_home"

TOKEN = os.environ.get("GH_TOKEN", "").strip()
TOKEN_MODE = ["аноним (GH_TOKEN пуст)"]

def api(path, method="GET", data=None, auth=True):
    body = json.dumps(data).encode() if data is not None else None
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "hologram-generator",
        "Content-Type": "application/json",
    }
    if TOKEN and auth:  # шрам 19:48Z (доктор): пустой заголовок = 401 вместо анонима
        headers["Authorization"] = f"token {TOKEN}"
    req = urllib.request.Request(f"{API}{path}", data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        return e.code, {"message": e.read().decode("utf-8", "replace")[:200]}

def paged(path, auth=True):
    out, page = [], 1
    while True:
        st, chunk = api(f"{path}{'&' if '?' in path else '?'}per_page=100&page={page}", auth=auth)
        if st != 200:
            raise RuntimeError(f"{path} → HTTP {st}")
        out.extend(chunk)
        if len(chunk) < 100:
            return out
        page += 1

def blob_sha(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\x00" % len(data) + data).hexdigest()

def fetch_universe():
    """Живая вселенная: публичный срез /users/OWNER (канон hologram.py).

    401/403 под токеном → честный анонимный пересбор (token_mode в отчёте).
    archived и default_branch — из того же среза: ни одного лишнего вызова."""
    global TOKEN
    try:
        recs = paged(f"/users/{OWNER}/repos?type=owner", auth=True)
        TOKEN_MODE[0] = "ACCOUNT_TOKEN (срез /users — публичный канон, лимит снят)"
    except RuntimeError as e:
        if "401" not in str(e) and "403" not in str(e):
            raise
        recs = paged(f"/users/{OWNER}/repos?type=owner", auth=False)
        TOKEN_MODE[0] = f"аноним ({str(e)[:60]})"
    uni = [{"name": r["name"], "desc": (r.get("description") or "")[:200],
            "lang": r.get("language") or "", "cluster": ""} for r in recs]
    archived = {r["name"] for r in recs if r.get("archived")}
    branches = {r["name"]: r.get("default_branch") or "main" for r in recs}
    return sorted(uni, key=lambda r: r["name"]), archived, branches

def fetch_canon():
    """Штатный код дома, без копий: hologram.py + seed из rtynbirf/hologram."""
    os.makedirs(TMP, exist_ok=True)
    out = {}
    for path in ("hologram.py", "universe.json"):
        st, f = api(f"/repos/{OWNER}/{CANON_REPO}/contents/{path}?ref=main")
        if st != 200:
            raise RuntimeError(f"канон {path} недоступен: HTTP {st} {f.get('message','')[:80]}")
        raw = base64.b64decode(f["content"])
        with open(os.path.join(TMP, os.path.basename(path)), "wb") as fh:
            fh.write(raw)
        out[path] = {"repo": f"{OWNER}/{CANON_REPO}", "path": path, "blob_sha": f["sha"]}
    return out

def pour_one(name, branch, fresh, root12, n):
    """Родная заливка одного осколка: GET → blob-сверка → PUT; гонка = перечитать."""
    path = f"/repos/{OWNER}/{name}/contents/hologram.json"
    msg = (f"ГОЛОГРАММА-ГЕНЕРАТОР: осколок перекован в доме · корень {root12} · "
           f"n={n} · рождён с \\n ({WAVE})")
    for attempt in range(4):
        try:
            st, f = api(f"{path}?ref={branch}")
            if st == 404:
                cur_sha, cur_raw = None, b""
            elif st == 200:
                cur_sha, cur_raw = f["sha"], base64.b64decode(f["content"])
            else:
                return (name, f"get_{st}", 0, str(f.get("message", ""))[:80])
            if cur_raw == fresh:                       # уже цел — не трогаем
                return (name, "already_ok", len(cur_raw), "")
            data = {"message": msg,
                    "content": base64.b64encode(fresh).decode(), "branch": branch}
            if cur_sha:
                data["sha"] = cur_sha
            st2, put = api(path, method="PUT", data=data)
            if st2 in (200, 201):
                kind = "born" if cur_sha is None else "poured"
                return (name, kind, len(fresh), put.get("commit", {}).get("sha", "?")[:12])
            if st2 in (409, 422) and attempt < 3:
                time.sleep(2 + attempt * 3); continue  # гонка перезаписи — перечитать
            if st2 == 403 and attempt < 3:
                time.sleep(20 + attempt * 10); continue  # вторичный лимит — честная пауза
            return (name, f"put_{st2}", 0, str(put.get("message", ""))[:80])
        except Exception as e:
            if attempt < 3:
                time.sleep(2 + attempt * 3); continue
            return (name, "err_net", 0, str(e)[:80])
    return (name, "err_retry", 0, "")

def write_report(report):
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    with open(REPORT, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
        fh.write("\n")  # отчёт тоже рождается с \n — закон един для дома

def main():
    dry = "--dry-run" in sys.argv
    t0 = time.monotonic()
    report = {"guard": "ГОЛОГРАММА-ГЕНЕРАТОР", "wave": WAVE,
              "law": "осколок рождается в доме и сразу с \\n; класс, не симптом (канон волн 8 и 49)"}
    try:
        uni, archived, branches = fetch_universe()
        report["token_mode"] = TOKEN_MODE[0]
        report["universe_source"] = (f"github-api /users/{OWNER}/repos (публичный срез канона): "
                                     f"тел {len(uni)}, архив {len(archived)}")
        canon = fetch_canon()
        report["code_source"] = canon["hologram.py"]
        report["seed_source"] = canon["universe.json"]
        seed = {r["name"]: r for r in json.load(open(os.path.join(TMP, "universe.json"), encoding="utf-8"))}
        for r in uni:
            r["cluster"] = seed.get(r["name"], {}).get("cluster", "")
        sys.path.insert(0, TMP)
        import hologram as H
        storage = H.carriers(uni, archived)
        shards, root = H.build(uni, R, storage)
        # локальная сборка целого ДО заливки (канон слоя 1.2)
        want, got = H.reconstruct(list(shards.values()))
        assert len(want) == len(uni) and len(got) == len(want), "локальная сборка не сошлась"
        state = {"root": root, "n": len(uni), "storage": sorted(storage)}
        report["r"] = R
        # gate: корень+носители не изменились и прошлый прогон чист → такт бесплатен
        prev = None
        if os.path.exists(REPORT):
            try:
                prev = json.load(open(REPORT, encoding="utf-8"))
            except Exception:
                prev = None
        if not dry and prev and prev.get("state") == state and not prev.get("fails") \
                and "crash" not in prev and prev.get("gate") == "reforge":
            print(f"GATE: корень {root[:12]}… и носители ({len(storage)}) не изменились, "
                  f"прошлый прогон без провалов — обход не делается")
            print(f"такт закрыт за {time.monotonic() - t0:.1f} c — расхода нет")
            return 0
        report["state"] = state
        report["gate"] = "reforge"
        fresh = {name: (json.dumps(shards[name], ensure_ascii=False, indent=1) + "\n").encode("utf-8")
                 for name in storage}
        for name, raw in fresh.items():                # закон рождения — проверен до заливки
            assert raw.endswith(b"\n"), name
            assert json.loads(raw) == shards[name], name
        if dry:
            print(f"DRY: вселенная {len(uni)}, носителей {len(storage)}, корень {root[:12]}…")
            print(f"DRY: сборка целого сошлась ({len(got)}/{len(want)}) — все осколки с \\n")
            plan = ", ".join(f"{n}[{branches.get(n, 'main')}]" for n in sorted(storage)[:10])
            print(f"DRY: заливка планировалась бы в {len(storage)} тел, первые 10: {plan}")
            print(f"DRY: hologram/universe.json был бы {len(uni)} записей с \\n")
            return 0
        results = []
        with ThreadPoolExecutor(max_workers=WORKERS) as ex:
            futs = {ex.submit(pour_one, n, branches.get(n, "main"), fresh[n], root[:12], len(uni)): n
                    for n in storage}
            for fut in as_completed(futs):
                results.append(fut.result())
                time.sleep(0.05)
        poured = sorted(r[0] for r in results if r[1] == "poured")
        born = sorted(r[0] for r in results if r[1] == "born")
        already = len([r for r in results if r[1] == "already_ok"])
        fails = sorted([r for r in results if r[1].startswith(("get_", "put_", "err_"))],
                       key=lambda r: r[0])
        report.update({"poured": poured, "born": born, "already_ok": already,
                       "fails": [{"repo": r[0], "code": r[1], "err": r[3]} for r in fails]})
        print(f"заливка: перезлито {len(poured)}, рождено {len(born)}, "
              f"уже целы {already}, провалов {len(fails)}")
        # hologram/universe.json — той же ковкой (тоже с \n, без пустых коммитов)
        uni_text = json.dumps(uni, ensure_ascii=False, indent=1) + "\n"
        st, f = api(f"/repos/{OWNER}/{CANON_REPO}/contents/universe.json?ref=main")
        if st == 200 and blob_sha(uni_text.encode("utf-8")) == f["sha"]:
            report["universe_json"] = "already_ok"
        elif st in (200, 404):
            body = {"message": f"ГОЛОГРАММА-ГЕНЕРАТОР: вселенная живая — n={len(uni)} ({WAVE})",
                    "content": base64.b64encode(uni_text.encode("utf-8")).decode(), "branch": "main"}
            if st == 200:
                body["sha"] = f["sha"]
            st2, put = api(f"/repos/{OWNER}/{CANON_REPO}/contents/universe.json",
                           method="PUT", data=body)
            report["universe_json"] = "updated" if st2 in (200, 201) else f"fail_{st2}"
        else:
            report["universe_json"] = f"fail_{st}"
        print("hologram/universe.json:", report["universe_json"])
        report["duration_s"] = round(time.monotonic() - t0, 1)
        report["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        write_report(report)
        if fails:
            print("честный красный: провалы заливки лежат в отчёте", file=sys.stderr)
            return 1
        return 0
    except Exception as e:
        report["crash"] = f"{type(e).__name__}: {str(e)[:300]}"
        report["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        report["duration_s"] = round(time.monotonic() - t0, 1)
        write_report(report)
        print(f"КРЭШ (честный красный): {report['crash']}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
