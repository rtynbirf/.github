#!/usr/bin/env python3
"""account_projections.py — генерация проекций из ACCOUNT.json (каталога организма).

Канон «АККАУНТ=API без адаптеров вендоров»: ACCOUNT.json — единственный источник
истины; всё наружу — только ПРОЕКЦИИ, генерируемые из него (никакой ручной логики:
удалил проекцию — перегенерировал, ничего не потеряно).

Проекции:
  llms.txt        — машинно-читаемый указатель организма для любых агентов
  mcp-manifest.json — статический манифест MCP-ресурсов (Model Context Protocol):
                    любой агент любого вендора читает организм без адаптеров

Режимы:
  build   — сгенерировать из ACCOUNT.json (рядом с ним)
  check   — пересгенерировать в память и сверить с файлами (гейт свежести)

stdlib-only. Проверяемо: python3 scripts/account_projections.py check
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

SCHEMA = "account-projections/1"


def load_manifest(path: str) -> dict:
    with open(path, encoding="utf-8") as stream:
        manifest = json.load(stream)
    if manifest.get("schema") != "account/1":
        raise SystemExit(f"неожиданная схема каталога: {manifest.get('schema')!r}")
    return manifest


def render_llms_txt(manifest: dict) -> str:
    owner = manifest["owner"]
    repos = manifest["repositories"]
    lines = [
        f"# {owner} — организм (account/1)",
        "",
        f"> Один файл = весь аккаунт: {manifest['repository_count']} репозиториев,",
        f"> мерkle-корень {manifest['merkle_root'][:16]}… Каталог: ACCOUNT.json.",
        f"> Канон: АККАУНТ=API без адаптеров вендоров — git+манифесты, вендор = транспорт.",
        "",
    ]
    for repo in repos:
        parts = [f"/{repo['name']}"]
        if repo.get("language"):
            parts.append(f"[{repo['language']}]")
        if repo.get("license"):
            parts.append(f"[{repo['license']}]")
        lines.append(" ".join(parts))
        topics = repo.get("topics") or []
        if topics:
            lines.append("  topics: " + ", ".join(topics))
        if repo.get("archived"):
            lines.append("  (архив)")
    lines += [
        "",
        "## Проверка целостности",
        "",
        "- каталог: python3 scripts/account_manifest.py verify",
        "- проекции: python3 scripts/account_projections.py check",
        "- целое из осколков: hologram (контур r=3)",
        "",
    ]
    return "\n".join(lines) + "\n"


def render_mcp_manifest(manifest: dict) -> dict:
    owner = manifest["owner"]
    repos = manifest["repositories"]
    return {
        "schema": SCHEMA,
        "generated_from": "ACCOUNT.json",
        "merkle_root": manifest["merkle_root"],
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "server": {
            "name": f"{owner}-organism",
            "version": "1",
            "description": "Статическая проекция организма: ресурсы читаются из git-клона "
                           "без вендорского API (голый clone = полный организм).",
        },
        "resources": [
            {
                "uri": "account://catalog",
                "name": "Каталог организма",
                "description": f"{manifest['repository_count']} репозиториев, мерkle-корень {manifest['merkle_root'][:16]}…",
                "mimeType": "application/json",
                "source": "ACCOUNT.json",
            },
            {
                "uri": "account://integrity",
                "name": "Целостность (мерkle-корень)",
                "description": "Пересборка каталога из живого API обязана давать тот же корень",
                "mimeType": "application/json",
                "source": "scripts/account_manifest.py verify",
            },
            {
                "uri": "account://repo/{name}",
                "name": "Репозиторий по имени",
                "description": "Запись каталога: ветка, лицензия, язык, темы",
                "mimeType": "application/json",
                "source": "ACCOUNT.json#/repositories",
                "count": len(repos),
            },
            {
                "uri": "account://llms",
                "name": "Указатель для агентов (llms.txt)",
                "description": "Машинно-читаемый список всех тел организма",
                "mimeType": "text/plain",
                "source": "llms.txt",
            },
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Проекции ACCOUNT/1")
    parser.add_argument("mode", choices=("build", "check"))
    parser.add_argument("--manifest", default="ACCOUNT.json")
    parser.add_argument("--llms", default="llms.txt")
    parser.add_argument("--mcp", default=".well-known/mcp-manifest.json")
    args = parser.parse_args()

    manifest = load_manifest(args.manifest)
    llms = render_llms_txt(manifest)
    mcp = render_mcp_manifest(manifest)

    if args.mode == "build":
        Path(args.llms).write_text(llms, encoding="utf-8")
        mcp_path = Path(args.mcp)
        mcp_path.parent.mkdir(parents=True, exist_ok=True)
        mcp_path.write_text(json.dumps(mcp, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(json.dumps({"llms": args.llms, "mcp": args.mcp,
                          "repos": manifest["repository_count"],
                          "root": manifest["merkle_root"][:16]}, ensure_ascii=False))
        return 0

    drift = []
    for path, fresh in ((args.llms, llms), (args.mcp, json.dumps(mcp, ensure_ascii=False, indent=1) + "\n")):
        try:
            current = Path(path).read_text(encoding="utf-8")
        except FileNotFoundError:
            drift.append(f"{path}: отсутствует")
            continue
        if current != fresh:
            drift.append(f"{path}: устарела (каталог изменился)")
    print(json.dumps({"verdict": "OK" if not drift else "DRIFT",
                      "drift": drift}, ensure_ascii=False))
    return 0 if not drift else 1


if __name__ == "__main__":
    raise SystemExit(main())
