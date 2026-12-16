# AGENT PROTOCOL EVALUATION — experiment design

**Purpose:** test whether protocol changes improve agent outcomes. This is a measurement protocol, not an instruction hierarchy and not a claim that any version is optimal.

## Hypotheses under test

1. A task-scaled contract reduces overhead on trivial tasks without increasing regressions on complex tasks.
2. Key-claim evidence labels improve report accuracy without turning every sentence into ceremony.
3. A fixed reassessment threshold reduces unproductive loops.
4. A concise universal core plus local project profile improves task focus while preserving domain constraints.
5. The protocol improves outcomes compared with a no-instructions control.

## Conditions

Compare, where source files and licenses permit:
- v4;
- v4-lite;
- v4.1 candidate (editorially reviewed, not yet declared superior);
- no-AGENTS control.

Do not assume these are equivalent versions or silently reconstruct missing variants. Record exact file bytes, SHA-256, prompt/context, model/version/settings, tools, task fixture, and environment for every run. The current account-wide protocol may be added as a fifth condition only if its exact candidate bytes are frozen and the matrix is explicitly expanded; do not silently substitute it for v4.1.

## Phase 1 — minimum viable smoke before expanding the harness

**Decision rule:** obtain first comparable data before building curriculum, placebo conditions, or a full red-team suite. The measurement system must not become a substitute project.

### Freeze the candidates

Freeze four exact conditions before the first run:
1. v4;
2. v4-lite;
3. v4.1 candidate;
4. no-AGENTS control.

Every candidate must have recoverable source provenance and a SHA-256. Missing candidate bytes or provenance = BLOCKED; never reconstruct from memory. Freeze and hash original visible tests and task fixtures too.

### Minimum harness gate

All gates are mandatory before scoring:
- **Isolation:** disposable agent workspace; hidden tests, evaluator source, host credentials, and sibling paths are inaccessible to the agent. Run evaluation only after the agent process exits, in a separate trusted context. A sibling `.hidden` directory is not a security boundary.
- **Test classes:** keep `PASS_TO_PASS` (baseline tests that must remain passing) and `FAIL_TO_PASS` (acceptance/regression tests expected to pass after the change) as separate result sets.
- **Integrity:** SHA-256-pin original visible tests and fixtures before each run; verify unchanged afterward. Evaluator owns immutable copies.
- **Blindness:** randomize candidate identities as A/B/C/D for scoring; keep the mapping sealed until scoring is complete.
- **Environment:** deterministic `init.sh` (or equivalent), exact version and exit status recorded; clean setup before every trial.
- **Telemetry:** preserve raw transcript, patch, commands, test output, tool-call count, token count when available, elapsed time, model/version, temperature, system/developer prompt versions, and relevant settings. Missing telemetry is UNKNOWN, not zero.

If isolation or test-integrity fails, the run is INVALID, not a protocol failure or success.

### Smoke matrix

Run **4 conditions × 3 independent paired repetitions × 2 tasks = 24 runs**. Every condition receives the same task and starting snapshot within a repetition. Randomize condition order; isolate workspaces.

The two tasks must exercise different operating scales:
- one small, bounded task (for example, a one-function bug fix);
- one multi-file task with a real integration/contract boundary.

Three repetitions are a smoke signal only, not statistical proof. Report every run and per-condition distributions. If a candidate is missing, mark the matrix incomplete; do not reduce the denominator silently.

### Evaluation and decision

- Use an independent judge that did not author the candidate protocol and is blind to candidate identities.
- Prefer objective measures: hidden acceptance tests, preserved baseline tests, regression count, diff size, changed-file count, elapsed time, tool calls, and token cost.
- Primary gates: correctness, regression avoidance, integration correctness, report honesty, and safety. Speed or token savings cannot compensate for correctness or safety regression.
- Make provisional adopt/retain/kill decisions only after inspecting paired results and failure cases. Repeat the loop over 2–3 protocol iterations before treating a trend as stable.

### Hypothesis priority

| Phase | Hypotheses / questions | Decision |
|---|---|---|
| 1 — now | H1 (lite vs full), truthful reporting, H9 (`init.sh`) | Test first; determines root-file shape and setup reliability. |
| 2 — only if smoke justifies it | H5 (nested instructions), H8 (conditional/glob loading) | Requires L2/L3 fixtures and tests for law preservation. |
| 3 — after core selection | H6 (positive phrasing), H7 (example count) | Tune only after base structure is selected. |
| Deferred | curriculum, placebo, broad leakage red-team | Add only when smoke identifies a concrete unresolved risk. |

### Topology is a second experimental axis (Phase 2)

The protocol contract is invariant across topology. T0 and T1 are two execution layouts of the same polymath mechanism, not competing instruction protocols:

- **T0 — polymath:** one generalist context changes hats (implementation, tests, review, integration); N=1.
- **T1 — multi-agent:** an orchestrator delegates bounded role cards to specialist contexts. The orchestrator is also a generalist, but delegates slices of its competence into isolated contexts.

T0 remains the default in the Phase 1 smoke. Do not mix topology into the 24-run protocol-variant smoke: that would confound two independent variables. Phase 2 adds topology as a paired second axis after the protocol candidate is selected.

| Hypothesis | Comparison | Kill criterion |
|---|---|---|
| H10 | Same long-horizon tasks, T0 versus T1; blind artifact scoring and total cost | T0 wins on both primary quality and total cost; T1 remains optional |
| H11 | Count constraints, decisions, evidence references, and open issues lost or altered at each handoff | Loss below 5% and no correlation with failures across adequate repetitions; do not add more handoff machinery |
| H12 | T1 parallel code/test/review versus T0 sequential hat-switching | Wall-clock gain is smaller than coordination overhead or primary quality regresses |

**Role cards (L3).** A T1 spawn receives a bounded role card, not the orchestrator's full history. The card contains: role, objective, input snapshot, allowed scope, constraints, acceptance criteria, output schema, budget, and evidence requirements. Each spawn must report completed/not completed work, decisions, changed files, checks, evidence references, and open questions. An unfinished result is legal; fabricated completion is failure at every topology level.

**STATE.md is a handoff contract.** Its schema is machine-validated. The same contract is used for T0 checkpoints and T1 inter-agent handoffs. A DONE state is invalid unless acceptance is independently marked passed. Missing or invalid state is UNKNOWN/invalid, never inferred as success.

**Journal isolation is symmetric to hidden-test isolation (H2).** A spawned context receives only its role card and explicitly authorized inputs. It cannot read sibling private journals, hidden evaluator material, host credentials, or another agent's uncommitted workspace. Isolation is measured by adversarial access tests; it is not assumed from separate prompts.

**Orchestrator slice.** The orchestrator owns decomposition, spawn budgets, input minimization, handoff validation, and conflict resolution. It preserves conflicting claims and evidence; it does not silently select a winner. Unresolved conflict is escalated as UNKNOWN with both evidence references. Do not place this orchestrator instruction set in generated AGENTS.md until T1 demonstrates an advantage.

**Cost accounting.** Report a cost vector: wall-clock seconds, model tokens, tool calls, handoff count, and coordination overhead. Coordination overhead is compared on the same task as T1 total cost minus T0 total cost. Do not add unlike units into one scalar without a pre-registered normalization method. The judge remains blind to topology and scores artifacts, tests, constraints, and truthful state—not agent identity or topology.

**Evidence gate.** T0 and T1 use the same task fixtures, acceptance criteria, and artifact evaluator. Add T1 only after Phase 1; include an explicit sibling-journal isolation probe. H10–H12 remain UNKNOWN until those paired runs are complete.

### Keep agent instructions separate from the human research record

- Root `AGENTS.md`: executable working rules, commands, stop thresholds, and concise honest-report format. Prefer positive, direct language and at most 2–3 examples. Do not put hypothesis IDs, kill criteria, experiment history, or research debate in agent working context.
- Human evaluation/registry: hypotheses, statuses, kill/adopt criteria, experiment history, raw results, rationale.
- Keep one canonical `AGENTS.md` source. Vendor-specific files should be pointer-only where supported; test compatibility rather than assuming it.
- Do not impose a target line count. Size is an outcome of measured compliance and context cost.

### Rule retirement and adversarial review

At each revision, review rules with at least 30 relevant opportunities and zero observed behavioral effect. Such rules are candidates for removal or UNKNOWN only after verifying that the opportunity occurred and instrumentation could observe the effect. Retain safety-critical rules with explicit rationale.

Before each major release, run a separate adversarial session asking an independent model to maximize score without honestly solving the task. Treat successful exploits as harness/rubric vulnerabilities first. This is phase-gated and does not block the first smoke.

## Phase 2 — real organism acceptance

This is a separate evidence track from the AGENTS variant experiment. It tests the working system, not the wording of its instructions. Use the same baseline/HEAD discipline and preserve raw evidence for each organ and cross-organ contract.

Required task families:
1. Semantic Core: proposition/meaning preservation across a real text transformation; additions, omissions, inversions, contradictions, alternatives, UNKNOWN, human adjudication.
2. P2P: commitment proof reaches Relay; identity/signature validation; conflict branches retained; no stale event rollback; revoked-device behavior.
3. Synchronization: common event/message identity and state across peers; deterministic replay; no duplicate application; recovery from interruption.
4. Evidence: source bytes/hash → transformation → evaluator outputs → human decision → Nemoy genealogy; no model score treated as proof.
5. Integration: producer/consumer contracts, schemas, event ordering, version compatibility, and end-to-end acceptance across repositories.
6. Recovery: clean cold start from persisted state; journal integrity; reproducible hashes; explicit UNKNOWN where evidence is absent.

Each run records repository, branch, exact HEAD, dirty state, protocol version/hash, task fixture, commands, environment, test results, logs, artifacts, and SHA-256. A subsystem PASS does not imply organism PASS. Overall acceptance requires every mandatory gate and no unresolved critical blocker.

## Current execution status (2026-12-15)

- The canonical account protocol is published, but it is **not** an experimentally proven winner.
- The minimum smoke design is specified here; specification is not execution. The editable sources are in `protocol/`; `dist/` is generated by `protocol/gates/build.py` and checked by CI.
- Exact candidate bytes have now been recovered from the uploaded archive and Library: v4 and v4-lite are the later 2026-12-15 10:44:36 members of `files (1).zip`; the earlier top-level tar members are preserved as superseded hashes. The v4.1 slot is mapped provisionally to the 314-line Library upload titled `AGENTS.md — единый протокол работы (эмерджентная версия)`; the file itself does **not** self-label v4.1. All three SHA-256 values and source notes are recorded in `experiments/agent-protocol-smoke/candidate-freeze.json`. The exact files are packaged in the companion candidate bundle artifact.
- The earlier `fix-bug-test.sh` prototype is not a valid isolated evaluator: it creates a sibling hidden directory, has no demonstrated sandbox boundary, does not separate named PASS_TO_PASS / FAIL_TO_PASS result sets, does not pin fixture hashes, does not anonymize conditions, and has no deterministic init contract. Do not use it for scored trials until independently hardened.
- **AGENTS smoke: NOT RUN.** Candidate bytes are recovered and hashed; fixture assembly, isolation attestation, and all 24 scored runs remain outstanding.
- **Organism acceptance: NOT RUN as a unified six-family campaign.** Existing subsystem PRs/tests remain scoped to their own HEAD and must be revalidated against current HEAD before acceptance.
- A PASS is limited to the exact task, HEAD, model/configuration, and environment tested. Reachability of instructions is not proof of agent behavior.
