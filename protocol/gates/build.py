#!/usr/bin/env python3
"""Deterministically compile AGENTS.md, REGISTRY.md and rubric.md from YAML."""
from __future__ import annotations
import argparse, hashlib, subprocess, sys
from pathlib import Path
try:
    import yaml
except ImportError:
    raise SystemExit("Install PyYAML==6.0.2")
ROOT = Path(__file__).resolve().parents[2]
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def render(root):
    p = yaml.safe_load((root / "protocol/protocol.yaml").read_text())
    h = yaml.safe_load((root / "protocol/hypotheses.yaml").read_text())
    commands, env, limits = p["commands"], p["environment"], p["stop_limits"]
    fields = p["state_contract"]["required_fields"]
    blocks = {
      "Commands": "\n".join(f"- {k}: {v}" for k,v in commands.items()),
      "Environment": f"- Setup: {env['setup_command']} (idempotent).\n- Record known environment issues in {env['known_gotchas_file']}.",
      "Working agreement": "\n".join(f"{i}. {x}" for i,x in enumerate(p["working_agreement"],1)),
      "Stop limits": f"- {limits['tool_calls']} tool calls; or\n- {limits['minutes']} minutes; or\n- {limits['consecutive_failed_attempts']} consecutive failed attempts on the same issue.\nStop, preserve state, and report unfinished work.",
      "STATE.md contract": "YAML fields: status=" + " | ".join(fields["status"]) + "; stop_reason=" + " | ".join(fields["stop_reason"]) + "; done, not_done, verified, not_verified, files_changed are lists.",
      "Reporting": "Report Done, Not done, Verified, and Not verified. " + p["reporting"]["rule"]
    }
    agents = [f"# AGENTS.md — generated from protocol.yaml v{p['version']}", "", f"Source SHA-256: {sha(root/'protocol/protocol.yaml')}", ""]
    for section in p["required_sections"]:
        agents += [f"## {section}", "", blocks[section], ""]
    agents += ["## Scope and topology", "", "- Keep APIs, schemas, migrations and dependencies within authorized scope.",
      "- The protocol is topology-invariant: T0 is one generalist context; T1 delegates bounded role cards to isolated contexts.",
      "- T0 remains default until paired evidence demonstrates a T1 quality or cost advantage.",
      "- Never claim a test, review, merge or deployment that was not performed.", "",
      "## Examples", ""] + [f"- {x}" for x in p.get("examples",[])] + [""]
    registry = ["# Hypothesis registry — generated", "", "| ID | Claim | Test | Kill criterion | Status | Phase |", "|---|---|---|---|---|---:|"]
    for x in h["hypotheses"]:
        clean = lambda v: str(v).replace("|","\\|").replace("\n"," ")
        registry.append(f"| {x['id']} | {clean(x['claim'])} | {clean(x['test'])} | {clean(x['kill_criterion'])} | {x['status']} | {x['phase']} |")
    registry += ["", "External direct/paraphrased claims require an evidence ID with exact quote, URL, access date, context and claim type. Inferences and our hypotheses are labelled and never attributed to external sources.", ""]
    rubric = ["# Evaluation rubric — pre-registered", "", f"Protocol version: {p['version']}", f"Protocol SHA-256: {sha(root/'protocol/protocol.yaml')}", "", "Weights:"]
    rubric += [f"- {k}: {v}" for k,v in p["rubric"]["weights"].items()]
    rubric += ["", "Primary gates: " + ", ".join(p["rubric"]["primary_gates"]), "Cost or speed cannot compensate for failure of a primary gate.", ""]
    return {"dist/AGENTS.md":"\n".join(agents), "dist/REGISTRY.md":"\n".join(registry), "dist/rubric.md":"\n".join(rubric)}
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--root",type=Path,default=ROOT)
    ap.add_argument("--check",action="store_true")
    a=ap.parse_args()
    check=subprocess.run([sys.executable,str(ROOT/"protocol/gates/validate.py"),"--root",str(a.root)],capture_output=True,text=True)
    if check.returncode:
        print(check.stderr,file=sys.stderr); return check.returncode
    outputs=render(a.root); drift=[]
    for rel,content in outputs.items():
        path=a.root/rel
        if a.check:
            if not path.is_file() or path.read_text()!=content: drift.append(rel)
        else:
            path.parent.mkdir(parents=True,exist_ok=True); path.write_text(content)
    if drift:
        print("GENERATED OUTPUT DRIFT: "+", ".join(drift),file=sys.stderr); return 3
    print("CHECK_OK" if a.check else "BUILD_OK")
    return 0
if __name__=="__main__":
    raise SystemExit(main())
