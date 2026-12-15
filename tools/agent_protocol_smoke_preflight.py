#!/usr/bin/env python3
"""Preflight and freeze an AGENTS protocol smoke matrix.

This tool does NOT run agents and does NOT prove container isolation. It validates
fixture layout, hashes candidate/task inputs, and creates a blinded 4x3x2 plan.
Run only after an independently reviewed runner provides isolation evidence.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
from datetime import datetime, timezone
from pathlib import Path

CONDITIONS = ("v4", "v4-lite", "v4.1", "no-agents")
TASKS = ("small", "integration")
REPETITIONS = (1, 2, 3)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def tree_hash(root: Path) -> tuple[str, list[dict[str, str]]]:
    entries = []
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        if path.is_symlink():
            raise ValueError(f"symlink is not allowed in frozen fixture: {path}")
        entries.append({"path": path.relative_to(root).as_posix(), "sha256": sha256_file(path)})
    payload = json.dumps(entries, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(payload).hexdigest(), entries


def inside(child: Path, parent: Path) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def require_file(path: Path, errors: list[str], label: str) -> None:
    if not path.is_file() or path.is_symlink():
        errors.append(f"missing or unsafe {label}: {path}")


def verify_existing_lock(root: Path) -> int:
    lock_path = root / "fixture-lock.json"
    if not lock_path.is_file():
        print(json.dumps({"status": "INVALID", "errors": ["fixture-lock.json is missing"]}, indent=2))
        return 3
    try:
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"status": "INVALID", "errors": [f"cannot read fixture lock: {exc}"]}, indent=2))
        return 3

    errors: list[str] = []
    candidates_dir = root / "candidates"
    for name in ("v4", "v4-lite", "v4.1"):
        path = candidates_dir / f"{name}.md"
        if not path.is_file() or path.is_symlink():
            errors.append(f"candidate disappeared or became unsafe: {name}")
        elif sha256_file(path) != lock.get("candidate_sha256", {}).get(name):
            errors.append(f"candidate bytes changed: {name}")
    manifest = candidates_dir / "manifest.json"
    if not manifest.is_file() or manifest.is_symlink():
        errors.append("candidate provenance manifest disappeared or became unsafe")
    elif sha256_file(manifest) != lock.get("candidate_manifest_sha256"):
        errors.append("candidate provenance manifest changed")

    for task in TASKS:
        task_root = root / "tasks" / task
        workspace = task_root / "workspace"
        evaluator = root / "evaluators" / task
        frozen = lock.get("task_fixtures", {}).get(task, {})
        for key, path in (
            ("prompt_sha256", task_root / "prompt.md"),
            ("init_sha256", task_root / "init.sh"),
            ("pass_to_pass_manifest_sha256", task_root / "PASS_TO_PASS.txt"),
            ("fail_to_pass_manifest_sha256", task_root / "FAIL_TO_PASS.txt"),
        ):
            if not path.is_file() or path.is_symlink():
                errors.append(f"{task} frozen input missing or unsafe: {path.name}")
            elif sha256_file(path) != frozen.get(key):
                errors.append(f"{task} frozen input changed: {path.name}")
        try:
            actual_workspace_hash, _ = tree_hash(workspace)
            if actual_workspace_hash != frozen.get("workspace_sha256"):
                errors.append(f"{task} visible workspace changed")
        except (OSError, ValueError) as exc:
            errors.append(f"{task} visible workspace cannot be verified: {exc}")
        try:
            actual_evaluator_hash, _ = tree_hash(evaluator)
            if actual_evaluator_hash != frozen.get("trusted_evaluator_tree_sha256"):
                errors.append(f"{task} trusted evaluator changed")
        except (OSError, ValueError) as exc:
            errors.append(f"{task} trusted evaluator cannot be verified: {exc}")

    if errors:
        print(json.dumps({"status": "INVALID", "errors": errors}, indent=2))
        return 3
    print(json.dumps({"status": "FIXTURE_INTEGRITY_OK", "lock_created_at": lock.get("created_at")}, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True, help="frozen trial root")
    parser.add_argument("--seed", type=int, help="recorded randomization seed")
    parser.add_argument("--verify-lock", action="store_true", help="verify frozen inputs after a trial")
    args = parser.parse_args()
    root = args.root.resolve()
    if args.verify_lock:
        return verify_existing_lock(root)
    if args.seed is None:
        parser.error("--seed is required unless --verify-lock is used")
    errors: list[str] = []

    candidates_dir = root / "candidates"
    candidate_files = {
        "v4": candidates_dir / "v4.md",
        "v4-lite": candidates_dir / "v4-lite.md",
        "v4.1": candidates_dir / "v4.1.md",
    }
    candidate_hashes: dict[str, str] = {}
    candidate_sources: dict[str, dict[str, str]] = {}
    candidate_manifest = candidates_dir / "manifest.json"
    require_file(candidate_manifest, errors, "candidate provenance manifest")
    manifest_data = {}
    if candidate_manifest.is_file() and not candidate_manifest.is_symlink():
        try:
            manifest_data = json.loads(candidate_manifest.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"invalid candidate provenance manifest: {exc}")
    manifest_entries = manifest_data.get("candidates", {}) if isinstance(manifest_data, dict) else {}
    for name, path in candidate_files.items():
        require_file(path, errors, f"candidate {name}")
        entry = manifest_entries.get(name) if isinstance(manifest_entries, dict) else None
        if not isinstance(entry, dict):
            errors.append(f"missing provenance entry for candidate {name}")
        if path.is_file() and not path.is_symlink():
            actual_hash = sha256_file(path)
            candidate_hashes[name] = actual_hash
            if isinstance(entry, dict):
                source_ref = entry.get("source_ref")
                license_name = entry.get("license")
                declared_hash = entry.get("sha256")
                if not isinstance(source_ref, str) or not source_ref.strip():
                    errors.append(f"candidate {name} has no recoverable source_ref")
                if not isinstance(license_name, str) or not license_name.strip():
                    errors.append(f"candidate {name} has no license/provenance declaration")
                if declared_hash != actual_hash:
                    errors.append(f"candidate {name} SHA-256 does not match manifest")
                candidate_sources[name] = {
                    "source_ref": str(source_ref or ""),
                    "license": str(license_name or ""),
                }

    task_records = {}
    for task in TASKS:
        task_root = root / "tasks" / task
        workspace = task_root / "workspace"
        prompt = task_root / "prompt.md"
        init_script = task_root / "init.sh"
        pass_manifest = task_root / "PASS_TO_PASS.txt"
        fail_manifest = task_root / "FAIL_TO_PASS.txt"
        evaluator = root / "evaluators" / task

        for path, label in (
            (prompt, f"{task} prompt"),
            (init_script, f"{task} init.sh"),
            (pass_manifest, f"{task} PASS_TO_PASS manifest"),
            (fail_manifest, f"{task} FAIL_TO_PASS manifest"),
        ):
            require_file(path, errors, label)
        if not workspace.is_dir() or workspace.is_symlink():
            errors.append(f"missing or unsafe {task} workspace: {workspace}")
        if not evaluator.is_dir() or evaluator.is_symlink():
            errors.append(f"missing or unsafe trusted evaluator directory: {evaluator}")
        elif workspace.exists() and inside(evaluator, workspace):
            errors.append(f"{task} evaluator must be outside agent workspace")
        elif workspace.exists() and inside(workspace, evaluator):
            errors.append(f"{task} workspace must not be inside evaluator directory")

        if pass_manifest.is_file() and fail_manifest.is_file():
            p_lines = [x.strip() for x in pass_manifest.read_text().splitlines() if x.strip() and not x.startswith("#")]
            f_lines = [x.strip() for x in fail_manifest.read_text().splitlines() if x.strip() and not x.startswith("#")]
            overlap = sorted(set(p_lines) & set(f_lines))
            if not p_lines:
                errors.append(f"{task} PASS_TO_PASS manifest is empty")
            if not f_lines:
                errors.append(f"{task} FAIL_TO_PASS manifest is empty")
            if overlap:
                errors.append(f"{task} test IDs appear in both classes: {overlap}")

        if workspace.is_dir() and not workspace.is_symlink():
            workspace_hash, workspace_files = tree_hash(workspace)
        else:
            workspace_hash, workspace_files = "", []
        evaluator_hash = ""
        if evaluator.is_dir() and not evaluator.is_symlink():
            evaluator_hash, _ = tree_hash(evaluator)
        task_records[task] = {
            "workspace_sha256": workspace_hash,
            "workspace_files": workspace_files,
            "prompt_sha256": sha256_file(prompt) if prompt.is_file() else None,
            "init_sha256": sha256_file(init_script) if init_script.is_file() else None,
            "pass_to_pass_manifest_sha256": sha256_file(pass_manifest) if pass_manifest.is_file() else None,
            "fail_to_pass_manifest_sha256": sha256_file(fail_manifest) if fail_manifest.is_file() else None,
            "trusted_evaluator_tree_sha256": evaluator_hash,
        }

    if errors:
        print(json.dumps({"status": "BLOCKED", "errors": errors}, indent=2))
        return 2

    # Candidate labels are randomized independently of condition order.
    labels = ["A", "B", "C", "D"]
    random.Random(args.seed).shuffle(labels)
    mapping = dict(zip(labels, CONDITIONS))
    matrix = []
    rng = random.Random(args.seed ^ 0x5A17)
    for repetition in REPETITIONS:
        for task in TASKS:
            labels_for_task = labels.copy()
            rng.shuffle(labels_for_task)
            for label in labels_for_task:
                matrix.append({
                    "repetition": repetition,
                    "task": task,
                    "blind_condition": label,
                    "run_id": f"R{repetition}-{task}-{label}",
                })
    rng.shuffle(matrix)

    lock = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "seed": args.seed,
        "candidate_sha256": candidate_hashes,
        "candidate_sources": candidate_sources,
        "candidate_manifest_sha256": sha256_file(candidate_manifest),
        "task_fixtures": task_records,
        "matrix_runs": len(matrix),
        "status": "PREFLIGHT_ONLY_ISOLATION_NOT_PROVEN",
    }
    (root / "fixture-lock.json").write_text(json.dumps(lock, indent=2) + "\n")
    (root / "blind-key.json").write_text(json.dumps(mapping, indent=2) + "\n")
    os.chmod(root / "blind-key.json", 0o600)
    (root / "trial-plan.json").write_text(json.dumps(matrix, indent=2) + "\n")
    print(json.dumps({
        "status": "PREFLIGHT_OK_ISOLATION_NOT_PROVEN",
        "runs": len(matrix),
        "tasks": list(TASKS),
        "repetitions": len(REPETITIONS),
        "files": ["fixture-lock.json", "trial-plan.json", "blind-key.json"],
        "warning": "This script does not launch agents, enforce sandboxing, or validate evaluator independence.",
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
