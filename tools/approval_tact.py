#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ТАКТ-ОДОБРЕНИЯ (approval tact) · дом-автомат против зависаний CI.

Каждый запуск:
  1. Осматривает все репозитории аккаунта: открытые PR dependabot и зависшие прогоны
     (status=action_required) — одобряет их, чтобы CI снова считал проверки.
  2. Зелёные чистые PR: approve + squash-merge.
  3. Конфликтные PR: локальный merge с main, версия-aware развязка конфликтов
     (берётся новейшая сторона), push в ветку PR, approve + auto-merge.
  4. Красные PR: собирает свидетельства (репозиторий, PR, прогон) в отчёт.
  5. Отчёт: единый трекинг-issue «[ТАКТ-ОДОБРЕНИЯ]» в repo контроля (.github),
     тело обновляется на свежий прогон, плюс компактный комментарий-пульс.

Безопасность: ни одна защита не обходится. Merge только через штатные API.
Если токен = GITHUB_TOKEN (github-actions[bot]), режим DRY: только отчёт,
без approve/merge/push (платформа запрещает таким токеном одобрять PR).
"""

import json
import os
import re
import subprocess
import tempfile
import urllib.request
import urllib.error

API = "https://api.github.com"
TOKEN = os.environ.get("TACT_TOKEN", "")
REPO_SLUG = os.environ.get("GITHUB_REPOSITORY", "rtynbirf/.github")
OWNER = REPO_SLUG.split("/")[0]
UA = "dom-approval-tact"
RUN_ID = os.environ.get("GITHUB_RUN_ID", "local")

VER_RE = re.compile(r"v?(\d+(?:\.\d+)+)")
SHA_RE = re.compile(r"@([0-9a-f]{7,40})(?:\s|$)")


def api(path, method="GET", body=None):
    req = urllib.request.Request(API + path,
                                 data=json.dumps(body).encode() if body is not None else None, method=method)
    req.add_header("Authorization", f"token {TOKEN}")
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", UA)
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            raw = r.read().decode()
            return r.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode())
        except Exception:
            return e.code, {}
    except Exception as e:
        return 0, {"err": str(e)}


def paged(path, limit=20):
    out, page = [], 1
    while page <= limit:
        st, res = api(f"{path}&page={page}" if "?" in path else f"{path}?page={page}")
        if st != 200 or not res:
            break
        if isinstance(res, list):
            chunk = res
        elif isinstance(res, dict):
            chunk = res.get("items", [])
        else:
            break
        if not chunk:
            break
        out += chunk
        if len(chunk) < 100:
            break
        page += 1
    return out


def verkey(text):
    m = VER_RE.findall(text)
    if m:
        return ("ver", max(tuple(int(x) for x in v.split(".")) for v in m))
    m = SHA_RE.search(text)
    if m:
        return ("sha", m.group(1))
    return ("none", 0)


def resolve_conflicts(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            content = f.read()
    except Exception:
        return False
    if "<<<<<<<" not in content:
        return True
    out, state, ours, theirs = [], 0, [], []
    for line in content.splitlines(keepends=True):
        if line.startswith("<<<<<<<"):
            state, ours, theirs = 1, [], []
        elif line.startswith("=======") and state == 1:
            state = 2
        elif line.startswith(">>>>>>>") and state in (1, 2):
            ko, kt = verkey("".join(ours)), verkey("".join(theirs))
            if kt[0] == "ver" and ko[0] == "ver":
                pick = theirs if kt[1] >= ko[1] else ours
            elif kt[0] != "none" and ko[0] == "none":
                pick = theirs
            elif ko[0] != "none" and kt[0] == "none":
                pick = ours
            else:
                pick = theirs
            out.extend(pick)
            state, ours, theirs = 0, [], []
        elif state == 0:
            out.append(line)
        elif state == 1:
            ours.append(line)
        elif state == 2:
            theirs.append(line)
    if state != 0:
        return False
    with open(path, "w", encoding="utf-8") as f:
        f.write("".join(out))
    return True


def git_env(tmpdir):
    ap = os.path.join(tmpdir, "askpass.sh")
    with open(ap, "w") as f:
        f.write('#!/bin/bash\ncase "$1" in\n  Username*) echo "x-access-token" ;;\n  Password*) echo "$TACT_TOKEN" ;;\nesac\n')
    os.chmod(ap, 0o700)
    env = dict(os.environ)
    env["GIT_ASKPASS"] = ap
    env["GIT_TERMINAL_PROMPT"] = "0"
    return env


def local_resolve(repo, num, branch, default_branch, tmpdir):
    """Локальная развязка: merge main -> конфликты -> push. Исходы строкой."""
    env = git_env(tmpdir)
    url = f"https://github.com/{repo}.git"
    work = os.path.join(tmpdir, repo.replace("/", "__") + str(num))
    try:
        r = subprocess.run(["git", "clone", "--filter=blob:none", "--no-checkout", url, work],
                           capture_output=True, text=True, timeout=300, env=env)
        if r.returncode != 0:
            return "clone-fail"
        for cmd in (["git", "config", "user.name", "dom-approval-tact"],
                    ["git", "config", "user.email", OWNER + "@users.noreply.github.com"],
                    ["git", "fetch", "-q", "origin",
                     f"+{default_branch}:refs/remotes/origin/{default_branch}",
                     f"+refs/pull/{num}/head"],
                    ):
            r = subprocess.run(cmd, cwd=work, capture_output=True, text=True, timeout=180, env=env)
            if r.returncode != 0:
                return "fetch-fail"
        r = subprocess.run(["git", "worktree", "add", "--detach", "wt", "FETCH_HEAD"],
                           cwd=work, capture_output=True, text=True, timeout=180, env=env)
        if r.returncode != 0:
            return "worktree-fail"
        wt = os.path.join(work, "wt")
        m = subprocess.run(["git", "merge", "--no-edit", f"origin/{default_branch}"],
                           cwd=wt, capture_output=True, text=True, timeout=180, env=env)
        if m.returncode != 0:
            conflicted = subprocess.run(["git", "diff", "--name-only", "--diff-filter=U"],
                                        cwd=wt, capture_output=True, text=True, timeout=60, env=env).stdout.split()
            if not conflicted:
                subprocess.run(["git", "merge", "--abort"], cwd=wt, capture_output=True, timeout=60, env=env)
                return "merge-fail"
            for f in conflicted:
                fp = os.path.join(wt, f)
                if not os.path.exists(fp) or not resolve_conflicts(fp):
                    subprocess.run(["git", "merge", "--abort"], cwd=wt, capture_output=True, timeout=60, env=env)
                    return "unresolved"
                subprocess.run(["git", "add", f], cwd=wt, capture_output=True, timeout=60, env=env)
            c = subprocess.run(["git", "commit", "--no-edit", "-m",
                                "Merge main: newest side kept per conflict law"],
                               cwd=wt, capture_output=True, text=True, timeout=120, env=env)
            if c.returncode != 0:
                return "commit-fail"
        diff = subprocess.run(["git", "diff", f"origin/{default_branch}...HEAD"],
                              cwd=wt, capture_output=True, text=True, timeout=120, env=env)
        if not diff.stdout.strip():
            return "superseded"
        p = subprocess.run(["git", "push", "origin", f"HEAD:refs/heads/{branch}"],
                           cwd=wt, capture_output=True, text=True, timeout=180, env=env)
        if p.returncode != 0:
            return "push-fail"
        return "pushed"
    except Exception as e:
        return "exc:" + str(e)[:60]
    finally:
        subprocess.run(["rm", "-rf", work], timeout=120)


def main():
    report = {
        "mode": None, "repos_scanned": 0, "action_required_approved": [],
        "merged": [], "automerge_set": [], "resolved_pushed": [], "superseded_closed": [],
        "reds": [], "no_runs": [], "errors": [],
    }
    # Режим: явный TACT_MODE, иначе по типу токена: ghs_* = GITHUB_TOKEN -> DRY.
    login = "?"
    st, me = api("/user")
    if st == 200 and isinstance(me, dict):
        login = me.get("login", "?")
    mode_env = os.environ.get("TACT_MODE", "").strip().lower()
    if mode_env in ("dry", "act"):
        report["mode"] = mode_env.upper()
    elif TOKEN.startswith("ghs_"):
        report["mode"] = "DRY"
    else:
        report["mode"] = "ACT"
    if TOKEN and report["mode"] == "DRY" and login == "?":
        login = "github-actions[bot] (предположительно)"
    if not TOKEN:
        print("NO_TOKEN — работа невозможна")
        raise SystemExit(1)
    print(f"identity={login} mode={report['mode']}")

    repos = paged(f"/users/{OWNER}/repos?per_page=100&sort=pushed")
    report["repos_scanned"] = len(repos)
    defaults = {r["full_name"]: r["default_branch"] for r in repos if isinstance(r, dict)}

    # GITHUB_TOKEN (DRY) ищет только внутри своего репо — честно ограничиваем срез.
    scope = f"repo:{REPO_SLUG}" if report["mode"] == "DRY" else f"user:{OWNER}"
    prs = paged(f"/search/issues?q=is:pr+is:open+author:app/dependabot+{scope}"
                f"&per_page=100&sort=updated", limit=8)
    print(f"open_dependabot_prs={len(prs)} scope={scope}")

    with tempfile.TemporaryDirectory() as tmp:
        for it in prs:
            repo = it["repository_url"].split("/repos/")[-1]
            num = it["number"]
            st, pr = api(f"/repos/{repo}/pulls/{num}")
            if st != 200 or not isinstance(pr, dict):
                report["errors"].append(f"{repo}#{num}: get-fail {st}")
                continue
            if pr.get("state") != "open" or pr.get("merged"):
                continue
            branch = (pr.get("head") or {}).get("ref", "")
            sha = (pr.get("head") or {}).get("sha", "")
            db = defaults.get(repo, "main")
            st, runs = api(f"/repos/{repo}/actions/runs?head_sha={sha}&per_page=30")
            wr = runs.get("workflow_runs", []) if st == 200 and isinstance(runs, dict) else []
            pending = red = green = False
            for r in wr:
                if r["head_sha"] != sha:
                    continue
                if r["status"] == "action_required":
                    if report["mode"] == "ACT":
                        api(f"/repos/{repo}/actions/runs/{r['id']}/approve", method="POST")
                    report["action_required_approved"].append(f"{repo}/{r['name']} #{num}")
                elif r["status"] != "completed":
                    pending = True
                elif r["conclusion"] in ("failure", "cancelled"):
                    red = True
                elif r["conclusion"] == "success":
                    green = True
            if not wr:
                report["no_runs"].append(f"{repo}#{num}")
                continue
            if pending:
                continue
            if red:
                run_url = next((r["html_url"] for r in wr if r["conclusion"] in ("failure", "cancelled")), "")
                report["reds"].append(f"{repo}#{num}: {it['title'][:70]} — {run_url}")
                continue
            if not green:
                continue
            if pr.get("mergeable") is False:
                res = "dry-skip" if report["mode"] == "DRY" else local_resolve(repo, num, branch, db, tmp)
                if res == "superseded":
                    if report["mode"] == "ACT":
                        api(f"/repos/{repo}/issues/{num}", method="PATCH",
                            body={"state": "closed", "state_reason": "not_planned"})
                        api(f"/repos/{repo}/issues/{num}/comments", method="POST",
                            body={"body": "ТАКТ: main уже содержит новейшую версию — PR закрыт как superseded."})
                    report["superseded_closed"].append(f"{repo}#{num}")
                elif res == "pushed":
                    api(f"/repos/{repo}/pulls/{num}/reviews", method="POST",
                        body={"event": "APPROVE",
                              "body": "ТАКТ: конфликт с main развязан локально (взятая новейшая сторона), пуш выполнен."})
                    st, _ = api(f"/repos/{repo}/pulls/{num}/auto-merge", method="PUT",
                                body={"merge_method": "squash"})
                    (report["automerge_set"] if st in (200, 201, 202) else report["resolved_pushed"]).append(
                        f"{repo}#{num} (am={st})")
                elif res != "dry-skip":
                    report["errors"].append(f"{repo}#{num}: resolve={res}")
                else:
                    report["errors"].append(f"{repo}#{num}: конфликт, режим DRY")
                continue
            if report["mode"] == "ACT":
                api(f"/repos/{repo}/pulls/{num}/reviews", method="POST",
                    body={"event": "APPROVE", "body": "ТАКТ: CI зелёный, одобрено и слито автоматом дома."})
                st, _ = api(f"/repos/{repo}/pulls/{num}/merge", method="PUT",
                            body={"merge_method": "squash",
                                  "commit_title": f"chore(deps): {it['title'][:60]} (#{num})"})
                if st == 200:
                    report["merged"].append(f"{repo}#{num}")
                else:
                    st2, _ = api(f"/repos/{repo}/pulls/{num}/auto-merge", method="PUT",
                                 body={"merge_method": "squash"})
                    if st2 in (200, 201, 202):
                        report["automerge_set"].append(f"{repo}#{num}")
                    else:
                        report["errors"].append(f"{repo}#{num}: merge={st}/am={st2}")
            else:
                report["merged"].append(f"{repo}#{num} (DRY)")

    body = render_report(report, login)
    upsert_issue(body, report)
    print("SUMMARY",
          json.dumps({k: (len(v) if isinstance(v, list) else v) for k, v in report.items()}))


def render_report(rep, login):
    def li(lst):
        return "\n".join("- " + x for x in lst[:60]) or "- (нет)"
    return (
        f"# ТАКТ-ОДОБРЕНИЯ · прогон {RUN_ID}\n\n"
        f"Режим: **{rep['mode']}** (identity `{login}`) · репозиториев осмотрено: {rep['repos_scanned']}\n\n"
        + (f"Ограничение DRY: GITHUB_TOKEN ищет PR только в `{REPO_SLUG}`; полный срез аккаунта даёт ACT-прогон.\n\n"
           if rep["mode"] == "DRY" else "")
        + f"## Зависшие прогоны разблокированы ({len(rep['action_required_approved'])})\n{li(rep['action_required_approved'])}\n\n"
        f"## Слито squash ({len(rep['merged'])})\n{li(rep['merged'])}\n\n"
        f"## auto-merge включён ({len(rep['automerge_set'])})\n{li(rep['automerge_set'])}\n\n"
        f"## Конфликт развязан, пуш выполнен ({len(rep['resolved_pushed'])})\n{li(rep['resolved_pushed'])}\n\n"
        f"## Закрыто superseded ({len(rep['superseded_closed'])})\n{li(rep['superseded_closed'])}\n\n"
        f"## Красные PR — требуют разбора ({len(rep['reds'])})\n{li(rep['reds'])}\n\n"
        f"## Без прогонов ({len(rep['no_runs'])})\n{li(rep['no_runs'])}\n\n"
        f"## Ошибки/остаточные ({len(rep['errors'])})\n{li(rep['errors'])}\n"
    )


def upsert_issue(body, rep):
    st, items = api(f"/repos/{REPO_SLUG}/issues?state=open&per_page=50")
    issue = None
    if st == 200 and isinstance(items, list):
        issue = next((i for i in items if (i.get("title") or "").startswith("[ТАКТ-ОДОБРЕНИЯ]")), None)
    if issue is None:
        st, created = api(f"/repos/{REPO_SLUG}/issues", method="POST",
                          body={"title": "[ТАКТ-ОДОБРЕНИЯ] регулярный такт против зависаний CI",
                                "body": body})
        if st in (200, 201):
            print("issue created", created.get("number"))
        return
    api(f"/repos/{REPO_SLUG}/issues/{issue['number']}", method="PATCH", body={"body": body})
    api(f"/repos/{REPO_SLUG}/issues/{issue['number']}/comments", method="POST",
        body={"body": f"Пульс такта {RUN_ID}: "
                      f"разблокировано {len(rep['action_required_approved'])}, "
                      f"слито {len(rep['merged'])}, авто-мёрдж {len(rep['automerge_set'])}, "
                      f"развязано {len(rep['resolved_pushed'])}, superseded {len(rep['superseded_closed'])}, "
                      f"красных {len(rep['reds'])}."})


if __name__ == "__main__":
    main()
