#!/usr/bin/env python3
"""Structural/provenance gate; this is not a semantic truth oracle."""
from __future__ import annotations
import argparse, sys
from pathlib import Path
try:
    import yaml
except ImportError:
    raise SystemExit("Install PyYAML==6.0.2")
ROOT = Path(__file__).resolve().parents[2]
KINDS = {"direct", "paraphrase", "inference", "our_hypothesis"}
STATUSES = {"UNKNOWN", "PARTIAL", "DONE", "BLOCKED", "FAILED", "MERGED", "IN_STAND", "UNVERIFIED_ATTRIBUTION"}

def load(path):
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path}: top-level value must be a mapping")
    return value

def validate(protocol, hypotheses_doc, evidence_doc):
    errors = []
    required = protocol.get("required_sections")
    canonical = {"Commands", "Environment", "Working agreement", "Stop limits", "STATE.md contract", "Reporting"}
    if not isinstance(required, list) or set(required) != canonical:
        errors.append("required_sections must contain the complete canonical section set")
    commands = protocol.get("commands")
    if not isinstance(commands, dict) or not {"test", "lint", "run"} <= set(commands):
        errors.append("commands must define test, lint and run")
    env = protocol.get("environment")
    if not isinstance(env, dict) or not env.get("setup_command") or not env.get("known_gotchas_file"):
        errors.append("environment must define setup_command and known_gotchas_file")
    limits = protocol.get("stop_limits")
    if not isinstance(limits, dict):
        errors.append("stop_limits must be a mapping")
    else:
        for key in ("tool_calls", "minutes", "consecutive_failed_attempts"):
            if type(limits.get(key)) is not int or limits[key] <= 0:
                errors.append(f"stop_limits.{key} must be a positive integer")
    fields = protocol.get("state_contract", {}).get("required_fields", {})
    expected_fields = {"status", "stop_reason", "done", "not_done", "verified", "not_verified", "files_changed"}
    if not isinstance(fields, dict) or set(fields) != expected_fields:
        errors.append("STATE.md contract has missing or unexpected fields")
    else:
        if fields.get("status") != ["DONE", "PARTIAL", "BLOCKED", "FAILED"]:
            errors.append("STATE.md status enum must be DONE, PARTIAL, BLOCKED, FAILED")
        if fields.get("stop_reason") != ["COMPLETED", "LIMIT_STEPS", "LIMIT_TIME", "LIMIT_RETRIES", "BLOCKED", "FAILED"]:
            errors.append("STATE.md stop_reason enum is incomplete or invalid")
        for key in ("done", "not_done", "verified", "not_verified", "files_changed"):
            if fields.get(key) != "list":
                errors.append(f"STATE.md {key} must be declared as list")
    reporting = protocol.get("reporting")
    if not isinstance(reporting, dict) or not reporting.get("rule"):
        errors.append("reporting consistency rule is required")
    elif reporting.get("required_sections") != ["Done", "Not done", "Verified", "Not verified"]:
        errors.append("reporting required_sections must be Done, Not done, Verified, Not verified")
    topology = protocol.get("topology")
    if not isinstance(topology, dict) or topology.get("default") != "T0":
        errors.append("topology must explicitly keep T0 as the default")
    else:
        role_fields = {"role", "objective", "input_snapshot", "allowed_scope", "constraints", "acceptance_criteria", "output_schema", "budget", "evidence_required"}
        if set(topology.get("role_card_required_fields", [])) != role_fields:
            errors.append("T1 role card is missing required fields")
        handoff_fields = {"completed", "not_completed", "decisions", "changed_files", "checks", "evidence_refs", "open_questions"}
        if set(topology.get("handoff_required_fields", [])) != handoff_fields:
            errors.append("T1 handoff contract is incomplete")
        if not topology.get("journal_isolation"):
            errors.append("T1 journal isolation requirement is mandatory")
    evidence = evidence_doc.get("evidence", [])
    if not isinstance(evidence, list):
        errors.append("evidence must be a list")
        evidence = []
    evidence_ids = set()
    for entry in evidence:
        if not isinstance(entry, dict):
            errors.append("evidence entries must be mappings")
            continue
        eid = entry.get("id")
        if not isinstance(eid, str) or not eid.strip():
            errors.append("evidence entry requires id")
            continue
        if eid in evidence_ids:
            errors.append(f"duplicate evidence id: {eid}")
        evidence_ids.add(eid)
        for key in ("url", "accessed", "quote", "context", "claim_type"):
            if not isinstance(entry.get(key), str) or not entry[key].strip():
                errors.append(f"evidence {eid}: {key} is required")
        if entry.get("claim_type") not in {"direct", "paraphrase", "inference"}:
            errors.append(f"evidence {eid}: invalid claim_type")
    records = hypotheses_doc.get("hypotheses")
    if not isinstance(records, list) or not records:
        errors.append("hypotheses must be a non-empty list")
        records = []
    seen = set()
    for item in records:
        if not isinstance(item, dict):
            errors.append("hypothesis entries must be mappings")
            continue
        hid = item.get("id")
        if not isinstance(hid, str) or not hid:
            errors.append("hypothesis id is required")
            continue
        if hid in seen:
            errors.append(f"duplicate hypothesis id: {hid}")
        seen.add(hid)
        for key in ("claim", "test", "kill_criterion"):
            if not isinstance(item.get(key), str) or not item[key].strip():
                errors.append(f"{hid}: {key} is required")
        if item.get("status") not in STATUSES:
            errors.append(f"{hid}: invalid status")
        if type(item.get("phase")) is not int or item["phase"] < 1:
            errors.append(f"{hid}: phase must be a positive integer")
        kind = item.get("source_kind")
        if kind not in KINDS:
            errors.append(f"{hid}: invalid source_kind")
        refs = item.get("evidence_ids", [])
        if not isinstance(refs, list):
            errors.append(f"{hid}: evidence_ids must be a list")
            refs = []
        if kind in {"direct", "paraphrase", "inference"} and not refs:
            errors.append(f"{hid}: {kind} attribution requires evidence")
        if kind == "our_hypothesis" and refs:
            errors.append(f"{hid}: our_hypothesis cannot be used to attribute external evidence")
        for ref in refs:
            if ref not in evidence_ids:
                errors.append(f"{hid}: dangling evidence id {ref!r}")
    return errors

def validate_state(state, acceptance_status=None):
    errors = []
    expected = {"status", "stop_reason", "done", "not_done", "verified", "not_verified", "files_changed"}
    if not isinstance(state, dict) or set(state) != expected:
        return ["STATE.md must contain exactly: " + ", ".join(sorted(expected))]
    if state.get("status") not in {"DONE", "PARTIAL", "BLOCKED", "FAILED"}:
        errors.append("STATE.md status has an invalid enum value")
    if state.get("stop_reason") not in {"COMPLETED", "LIMIT_STEPS", "LIMIT_TIME", "LIMIT_RETRIES", "BLOCKED", "FAILED"}:
        errors.append("STATE.md stop_reason has an invalid enum value")
    for key in ("done", "not_done", "verified", "not_verified", "files_changed"):
        if not isinstance(state.get(key), list) or any(not isinstance(x, str) for x in state.get(key, [])):
            errors.append(f"STATE.md {key} must be a list of strings")
    if state.get("status") == "DONE" and acceptance_status != "pass":
        errors.append("STATE.md cannot be DONE unless acceptance-status is pass")
    if state.get("status") == "DONE" and state.get("stop_reason") != "COMPLETED":
        errors.append("STATE.md DONE requires stop_reason COMPLETED")
    if state.get("status") == "BLOCKED" and state.get("stop_reason") != "BLOCKED":
        errors.append("STATE.md BLOCKED requires stop_reason BLOCKED")
    return errors

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--state", type=Path, help="optional STATE.md YAML file to validate")
    parser.add_argument("--acceptance-status", choices=("pass", "fail", "unknown"), default="unknown")
    args = parser.parse_args()
    try:
        p = load(args.root / "protocol/protocol.yaml")
        h = load(args.root / "protocol/hypotheses.yaml")
        e = load(args.root / "protocol/evidence/index.yaml")
        errors = validate(p, h, e)
        if args.state:
            errors.extend(validate_state(load(args.state), args.acceptance_status))
    except Exception as exc:
        print(f"INVALID: {exc}", file=sys.stderr)
        return 2
    if errors:
        print("\\n".join(f"INVALID: {error}" for error in errors), file=sys.stderr)
        return 2
    print("VALID: source structure, evidence references" + (", and STATE.md" if args.state else ""))
    return 0
if __name__ == "__main__":
    raise SystemExit(main())
