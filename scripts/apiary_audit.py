#!/usr/bin/env python3
"""Full apiary audit: scan all repos, check README/tests/CI/license/state.
Output: JSON report with per-repo findings.

Usage:
    GITHUB_TOKEN=ghp_xxx python3 scripts/apiary_audit.py > apiary_audit.json
"""
import json
import os
import urllib.request
import urllib.parse

TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
OWNER = "rtynbirf"
HEADERS = {"Authorization": f"token {TOKEN}", "Accept": "application/vnd.github+json"} if TOKEN else {"Accept": "application/vnd.github+json"}


def api(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode())


def fetch_all_repos():
    repos = []
    page = 1
    while True:
        batch = api(f"https://api.github.com/users/{OWNER}/repos?per_page=100&page={page}&type=public&sort=updated&direction=desc")
        if not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return repos


def check_repo_files(repo_name):
    """Check what files exist in repo root."""
    try:
        contents = api(f"https://api.github.com/repos/{OWNER}/{repo_name}/contents/")
        files = [f["name"] for f in contents if f["type"] == "file"]
        dirs = [f["name"] for f in contents if f["type"] == "dir"]
        return files, dirs, None
    except Exception as e:
        return [], [], str(e)


def check_workflows(repo_name):
    """Check CI workflows."""
    try:
        contents = api(f"https://api.github.com/repos/{OWNER}/{repo_name}/contents/.github/workflows")
        if isinstance(contents, list):
            return [f["name"] for f in contents if f["type"] == "file"], None
        return [], None
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return [], None
        return [], str(e)
    except Exception as e:
        return [], str(e)


def check_license(repo_name, root_files):
    """Check for LICENSE file."""
    return any(f.upper().startswith("LICENSE") for f in root_files)


def check_readme(root_files):
    return any(f.upper() == "README.MD" for f in root_files)


def check_tests(dirs, root_files):
    """Check for test files or test directory."""
    has_test_dir = "tests" in dirs or "test" in dirs
    has_test_files = any(f.startswith("test_") or f.endswith("_test.py") for f in root_files)
    return has_test_dir or has_test_files


def main():
    print(f"Fetching all repos for {OWNER}...", file=__import__('sys').stderr)
    repos = fetch_all_repos()
    print(f"Got {len(repos)} repos. Auditing each...", file=__import__('sys').stderr)

    report = []
    for i, r in enumerate(repos):
        name = r["name"]
        print(f"  [{i+1}/{len(repos)}] {name}", file=__import__('sys').stderr)
        files, dirs, err = check_repo_files(name)
        workflows, wf_err = check_workflows(name)
        entry = {
            "name": name,
            "size_kib": r.get("size", 0),
            "size_mib": round(r.get("size", 0) / 1024, 2),
            "pushed_at": r.get("pushed_at"),
            "default_branch": r.get("default_branch"),
            "archived": r.get("archived", False),
            "fork": r.get("fork", False),
            "topics": r.get("topics", []),
            "has_license": r.get("license") is not None or check_license(name, files),
            "license_name": r.get("license", {}).get("key") if r.get("license") else None,
            "has_readme": check_readme(files),
            "has_tests": check_tests(dirs, files),
            "has_ci": len(workflows) > 0,
            "ci_workflows": workflows,
            "root_files": files,
            "root_dirs": dirs,
            "fat": r.get("size", 0) > 10240,  # > 10 MiB
            "fetch_error": err or wf_err,
        }
        # Determine "not done" items
        not_done = []
        if not entry["has_readme"]:
            not_done.append("NO_README")
        if not entry["has_license"]:
            not_done.append("NO_LICENSE")
        if not entry["has_tests"]:
            not_done.append("NO_TESTS")
        if not entry["has_ci"]:
            not_done.append("NO_CI")
        if entry["fat"]:
            not_done.append("FAT_REPO")
        if entry["archived"]:
            not_done.append("ARCHIVED")
        if entry["fetch_error"]:
            not_done.append(f"FETCH_ERROR:{entry['fetch_error'][:50]}")
        if not entry["topics"]:
            not_done.append("NO_TOPICS")
        entry["not_done"] = not_done
        report.append(entry)

    # Summary
    summary = {
        "total_repos": len(report),
        "with_readme": sum(1 for r in report if r["has_readme"]),
        "with_license": sum(1 for r in report if r["has_license"]),
        "with_tests": sum(1 for r in report if r["has_tests"]),
        "with_ci": sum(1 for r in report if r["has_ci"]),
        "fat_repos": sum(1 for r in report if r["fat"]),
        "archived": sum(1 for r in report if r["archived"]),
        "no_topics": sum(1 for r in report if not r["topics"]),
    }
    output = {"summary": summary, "repos": report}
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
