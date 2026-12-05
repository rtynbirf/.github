#!/usr/bin/env python3
"""Create reviewable PRs that propagate the marked account mandate to active repos.

Dry-run is the default. No direct writes to default branches and no auto-merge.
Only the ACCOUNT-ORGANISM-MANDATE block is replaced; local AGENTS rules survive.
Requires GITHUB_TOKEN with read access to the account and Contents + Pull requests
write access on target repositories when --apply is supplied.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone

API = "https://api.github.com"
OWNER = "rtynbirf"
BEGIN = "<!-- ACCOUNT-ORGANISM-MANDATE:BEGIN -->"
END = "<!-- ACCOUNT-ORGANISM-MANDATE:END -->"


class GitHub:
    def __init__(self, token: str):
        self.token = token

    def request(self, method: str, path: str, payload=None):
        data = json.dumps(payload).encode() if payload is not None else None
        req = urllib.request.Request(
            API + path, data=data, method=method,
            headers={"Authorization": f"Bearer {self.token}",
                     "Accept": "application/vnd.github+json",
                     "X-GitHub-Api-Version": "2022-11-28",
                     "User-Agent": "account-organism-mandate-sync"})
        try:
            with urllib.request.urlopen(req, timeout=30) as response:
                raw = response.read().decode("utf-8")
                return response.status, json.loads(raw) if raw else {}
        except urllib.error.HTTPError as error:
            raw = error.read().decode("utf-8", "replace")
            try:
                body = json.loads(raw)
            except json.JSONDecodeError:
                body = {"message": raw}
            return error.code, body


def extract_block(text: str) -> str:
    start = text.find(BEGIN)
    end = text.find(END)
    if start < 0 or end < start:
        raise ValueError("canonical AGENTS.md has no complete mandate markers")
    return text[start:end + len(END)]


def merge_block(existing: str, block: str) -> tuple[str, bool]:
    start = existing.find(BEGIN)
    end = existing.find(END)
    if start >= 0 and end >= start:
        end += len(END)
        updated = existing[:start] + block + existing[end:]
    else:
        lines = existing.splitlines(keepends=True)
        insert_at = 1 if lines and lines[0].startswith("#") else 0
        lines.insert(insert_at, "\n" + block + "\n\n")
        updated = "".join(lines)
    return updated, updated != existing


def all_repositories(gh: GitHub) -> list[dict]:
    result = []
    page = 1
    while True:
        status, payload = gh.request(
            "GET", f"/user/repos?affiliation=owner&per_page=100&page={page}&sort=full_name")
        if status != 200:
            raise RuntimeError(f"cannot list repositories: HTTP {status}: {payload}")
        result.extend(row for row in payload if row.get("owner", {}).get("login", "").lower() == OWNER)
        if len(payload) < 100:
            return result
        page += 1


def get_file(gh: GitHub, repo: str, branch: str):
    status, payload = gh.request("GET", f"/repos/{repo}/contents/AGENTS.md?ref={branch}")
    if status == 404:
        return None, None
    if status != 200:
        raise RuntimeError(f"{repo}: read AGENTS.md failed: HTTP {status}: {payload}")
    content = base64.b64decode(payload["content"]).decode("utf-8")
    return content, payload["sha"]


def create_pr_for_repo(gh: GitHub, repo: dict, block: str, apply: bool, stamp: str):
    full_name = repo["full_name"]
    if repo.get("owner", {}).get("login", "").lower() == OWNER and repo["name"] in ("rtynbirf", ".github"):
        return {"repo": full_name, "status": "canonical-source"}
    if repo.get("archived"):
        return {"repo": full_name, "status": "archived-skip"}

    base = repo["default_branch"]
    content, old_sha = get_file(gh, full_name, base)
    updated, changed = merge_block(content or "", block)
    if not changed:
        return {"repo": full_name, "status": "already-current"}

    branch = f"agent-mandate/sync-{stamp}"
    plan = {"repo": full_name, "base": base, "branch": branch,
            "status": "would-open-pr", "had_agents_file": content is not None}
    if not apply:
        return plan
    status, existing = gh.request("GET", f"/repos/{full_name}/pulls?state=open&head={OWNER}:{branch}")
    if status == 200 and existing:
        return {**plan, "status": "already-open", "pr": existing[0].get("html_url")}

    status, ref = gh.request("GET", f"/repos/{full_name}/git/ref/heads/{base}")
    if status != 200:
        return {**plan, "status": "error", "error": f"base ref HTTP {status}: {ref}"}
    base_sha = ref["object"]["sha"]
    status, created = gh.request("POST", f"/repos/{full_name}/git/refs",
                                  {"ref": f"refs/heads/{branch}", "sha": base_sha})
    if status not in (201,):
        return {**plan, "status": "error", "error": f"branch create HTTP {status}: {created}"}

    payload = {"message": "docs(agents): sync account organism mandate",
               "content": base64.b64encode(updated.encode("utf-8")).decode("ascii"),
               "branch": branch}
    if old_sha:
        payload["sha"] = old_sha
    status, commit = gh.request("PUT", f"/repos/{full_name}/contents/AGENTS.md", payload)
    if status not in (200, 201):
        return {**plan, "status": "error", "error": f"contents update HTTP {status}: {commit}"}

    status, pr = gh.request("POST", f"/repos/{full_name}/pulls", {
        "title": "docs(agents): sync account organism mandate",
        "head": branch, "base": base,
        "body": ("Automated, reviewable propagation of the canonical "
                 "ACCOUNT-ORGANISM-MANDATE block. Local repository rules are "
                 "preserved; only the marked block is inserted/replaced. "
                 "No auto-merge is performed.")})
    if status != 201:
        return {**plan, "status": "error", "error": f"PR create HTTP {status}: {pr}"}
    return {**plan, "status": "pr-opened", "pr": pr.get("html_url")}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-repo", default=f"{OWNER}/{OWNER}")
    parser.add_argument("--source-ref", default="main")
    parser.add_argument("--apply", action="store_true", help="create branches, commits and PRs; default is dry-run")
    parser.add_argument("--token-env", default="GITHUB_TOKEN")
    parser.add_argument("--json-out")
    args = parser.parse_args(argv)
    token = os.environ.get(args.token_env, "")
    if not token:
        parser.error(f"environment variable {args.token_env} is required")
    gh = GitHub(token)

    status, source = gh.request("GET", f"/repos/{args.source_repo}/contents/AGENTS.md?ref={args.source_ref}")
    if status != 200:
        parser.error(f"cannot read canonical source: HTTP {status}: {source}")
    source_text = base64.b64decode(source["content"]).decode("utf-8")
    block = extract_block(source_text)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    results = []
    for repo in all_repositories(gh):
        try:
            results.append(create_pr_for_repo(gh, repo, block, args.apply, stamp))
        except Exception as error:
            results.append({"repo": repo.get("full_name"), "status": "error", "error": str(error)})

    report = {"schema": "account-mandate-sync/v1", "source": args.source_repo,
              "source_ref": args.source_ref, "mode": "apply" if args.apply else "dry-run",
              "results": results,
              "counts": {key: sum(1 for row in results if row["status"] == key)
                         for key in sorted({row["status"] for row in results})}}
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    print(rendered)
    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as output:
            output.write(rendered + "\n")
    return 1 if any(row["status"] == "error" for row in results) else 0


if __name__ == "__main__":
    sys.exit(main())
