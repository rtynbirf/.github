#!/usr/bin/env python3
"""ACCOUNT/1 — единый машинный каталог организма rtynbirf.

Один файл = весь аккаунт: состав флота, схемы, мерkle-корень.
Цель (канон «АККАУНТ=API без адаптеров вендоров»): любой клиент на любом
транспорте читает организм одним файлом из голого клона — без вендорского API.

Режимы:
  build  — собрать ACCOUNT.json (публичная перечислялка; GITHUB_TOKEN опционален
           и повышает полноту: archived-статусы и pushed_at точнее)
  verify — пересобрать в память и сверить с существующим ACCOUNT.json

stdlib-only. Меркл: sha256 канонического JSON каждой записи → sha256
отсортированного конкатената — воспроизводимо оффлайн по тем же данным.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
import urllib.parse
import urllib.request

API = "https://api.github.com"
OWNER = "rtynbirf"
SCHEMA = "account/1"
USER_AGENT = "account-manifest/1"


def http_get(path: str, token: str | None) -> tuple[int, object]:
    headers = {"Accept": "application/vnd.github+json", "User-Agent": USER_AGENT}
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(API + path, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, json.loads(resp.read() or b"null")
    except urllib.error.HTTPError as error:
        try:
            return error.code, json.loads(error.read() or b"null")
        except json.JSONDecodeError:
            return error.code, None


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def enumerate_repositories(token: str | None, owner: str = OWNER) -> list[dict]:
    """Публичная перечислялка — транспорт-агностична (не требует owner-токена)."""
    found: dict[str, dict] = {}
    page = 1
    while True:
        query = urllib.parse.urlencode({"per_page": 100, "page": page})
        status, payload = http_get(f"/users/{owner}/repos?{query}", token)
        if status != 200 or not isinstance(payload, list):
            raise SystemExit(f"перечисление не удалось: HTTP {status}")
        if not payload:
            break
        for item in payload:
            if isinstance(item, dict) and item.get("owner", {}).get("login") == owner:
                found[item["full_name"]] = item
        if len(payload) < 100:
            break
        page += 1
        time.sleep(0.4)
    return sorted(found.values(), key=lambda item: item["full_name"])


def entry_for(repo: dict) -> dict:
    """Минимальная, стабильная запись: без timestamps-шума (иначе корень плывёт)."""
    return {
        "name": repo["name"],
        "default_branch": repo.get("default_branch"),
        "archived": bool(repo.get("archived")),
        "topics": sorted(repo.get("topics") or []),
        "has_issues": bool(repo.get("has_issues")),
        "license": (repo.get("license") or {}).get("spdx_id"),
        "language": repo.get("language"),
    }


def build(token: str | None) -> dict:
    repos = enumerate_repositories(token)
    entries = [entry_for(r) for r in repos]
    leaf_hashes = [hashlib.sha256(canonical(e)).hexdigest() for e in entries]
    root = hashlib.sha256("".join(leaf_hashes).encode("ascii")).hexdigest()
    return {
        "schema": SCHEMA,
        "owner": OWNER,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "repository_count": len(entries),
        "merkle_root": root,
        "merkle_algorithm": "sha256(canonical_entry) per repo -> sha256(concat sorted)",
        "verification": {
            "command": "python3 scripts/account_manifest.py verify",
            "note": "пересборка из живого API должна давать тот же merkle_root "
                    "(состав/топики меняются — дрейф виден явно)",
        },
        "repositories": entries,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="ACCOUNT/1 каталог организма")
    parser.add_argument("mode", choices=("build", "verify"))
    parser.add_argument("--out", default="ACCOUNT.json")
    args = parser.parse_args()
    token = os.environ.get("GITHUB_TOKEN") or None
    manifest = build(token)
    if args.mode == "build":
        with open(args.out, "w", encoding="utf-8") as stream:
            json.dump(manifest, stream, ensure_ascii=False, indent=1, sort_keys=True)
            stream.write("\n")
        print(json.dumps({
            "repository_count": manifest["repository_count"],
            "merkle_root": manifest["merkle_root"],
            "out": args.out,
        }, ensure_ascii=False))
        return 0
    try:
        with open(args.out, encoding="utf-8") as stream:
            current = json.load(stream)
    except FileNotFoundError:
        print("ACCOUNT.json отсутствует", file=sys.stderr)
        return 2
    same_root = current.get("merkle_root") == manifest["merkle_root"]
    same_count = current.get("repository_count") == manifest["repository_count"]
    print(json.dumps({
        "root_match": same_root,
        "count_match": same_count,
        "recorded_root": current.get("merkle_root"),
        "live_root": manifest["merkle_root"],
        "verdict": "OK" if (same_root and same_count) else "DRIFT",
    }, ensure_ascii=False))
    return 0 if (same_root and same_count) else 1


if __name__ == "__main__":
    raise SystemExit(main())
