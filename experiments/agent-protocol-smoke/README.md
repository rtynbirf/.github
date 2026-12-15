# AGENTS protocol smoke preflight

This is the Phase 1 fixture-freezing gate, not an agent runner.

## Required frozen layout

```text
trial/
  candidates/
    v4.md
    v4-lite.md
    v4.1.md
    manifest.json
  tasks/
    small/
      prompt.md
      init.sh
      workspace/
      PASS_TO_PASS.txt
      FAIL_TO_PASS.txt
    integration/
      prompt.md
      init.sh
      workspace/
      PASS_TO_PASS.txt
      FAIL_TO_PASS.txt
  evaluators/
    small/
    integration/
```

The `no-agents` condition omits agent instructions; it is not an empty fabricated candidate. The recovered byte-exact candidates are packaged in the companion `agent-protocol-candidates.zip` artifact; extract it into the trial root so that `candidates/v4.md`, `candidates/v4-lite.md`, `candidates/v4.1.md`, and `candidates/manifest.json` exist. The canonical hash/provenance record is `candidate-freeze.json`. The companion bundle SHA-256 is recorded in `candidate-bundle.sha256` (current artifact digest: `e4c2196800b5f355eeb937e12a8944081a99a6cf61df37f35cf22ef3c7e00219`). The v4.1 assignment is explicitly provisional because the source file itself is titled only `AGENTS.md — единый протокол работы (эмерджентная версия)`. The preflight rejects missing provenance or byte mismatches. Each test manifest contains stable test IDs, one per line; comments begin with `#`. Both manifests must be non-empty and disjoint.

## Run

```bash
python3 tools/agent_protocol_smoke_preflight.py --root /absolute/path/to/trial --seed 7173
```

The preflight freezes candidate, workspace, prompt, setup, test-manifest, and evaluator hashes; emits a randomized 24-run plan; and writes a mode-0600 blind key. Keep `blind-key.json` out of agent and judge workspaces until scoring is complete. After each trial, run `python3 tools/agent_protocol_smoke_preflight.py --root /absolute/path/to/trial --verify-lock`; any changed candidate, visible fixture, manifest, or trusted evaluator returns `INVALID`.

## Critical limitation

`PREFLIGHT_OK_ISOLATION_NOT_PROVEN` means only that expected inputs exist and are hashable. The script does **not** run agents, enforce a sandbox, prove evaluator inaccessibility, run tests, or establish an independent judge. Before scoring, a separately reviewed runner must create a disposable workspace per run, prove hidden evaluator and host credentials are inaccessible, never mount evaluator material into the agent container, terminate the agent before evaluation, preserve baseline tests, and capture transcripts, patches, commands, test output, elapsed time, model/configuration, and available token/tool telemetry.

Any failed isolation or fixture-integrity gate invalidates the run. Preflight success is not a smoke-test PASS.
