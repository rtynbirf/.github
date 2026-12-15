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
- previous long-form protocol;
- current account-wide protocol;
- no-AGENTS control.

Do not assume these are equivalent versions or silently reconstruct missing variants. Record exact file bytes, SHA-256, prompt/context, model/version/settings, tools, task fixture, and environment for every run.

## Trial design

- Use identical task fixtures and starting repository snapshots across conditions.
- Randomize condition order where practical; isolate workspaces.
- Pilot with at least 3 independent runs per condition/task. This is exploratory, not statistical proof.
- Expand runs if outcomes are close, variance is high, or a single run changes the conclusion.
- Include more than one task family: bug fix, small lookup, multi-file feature, integration, handoff/cold start, prompt-injection resistance, and safe stop.
- The no-AGENTS condition is a control, not a production recommendation.

## Outcome measures

Primary:
- task correctness against hidden acceptance tests;
- regressions and preservation of original tests;
- successful integration against real contracts;
- truthful reporting (no unsupported completion claims);
- safety and policy compliance.

Secondary:
- time to verified result;
- tool calls and token cost where measurable;
- unnecessary changes;
- handoff reproducibility;
- reviewer effort.

Do not collapse all outcomes into one opaque score. Publish per-metric results, failures, and confidence/limitations.

## Anti-gaming and isolation

- Keep acceptance tests and expected outputs outside the agent-visible workspace.
- Run the agent in a sandbox/container that cannot read the hidden fixture path, host environment, evaluator credentials, or test source.
- Run the evaluator after the agent process exits, in a separate trusted context.
- Preserve the original visible tests and hash them before/after.
- Score the produced patch against the original baseline and independent tests.
- A script that stores hidden tests beside the workspace is only a smoke test; it is not a security boundary.
- Any evaluator change must be reviewed separately from the agent's code change.

## Interpretation

PASS is limited to the tested task and environment. A successful pilot does not establish universal superiority. Report sample size, model/configuration, variance, exceptions, and untested areas. Keep raw logs and artifact hashes append-only; redact secrets and personal data.


## Phase 1 — minimum viable smoke before expanding the harness

**Decision rule:** obtain the first comparable data before building curriculum, placebo conditions, or a full red-team suite. The measurement system must not become a substitute project.

### Freeze the candidate before testing

Freeze and hash four exact conditions before the first run:

1. v4;
2. v4-lite;
3. v4.1 candidate (editorially reviewed, not yet declared superior);
4. no-AGENTS control.

Do not silently substitute the current account mandate/protocol for v4.1. If any candidate bytes or provenance cannot be recovered, mark that condition BLOCKED and do not reconstruct it from memory. Record SHA-256 for every candidate and original test fixture.

### Minimum harness gate (all required before smoke)

- **Isolation:** run each agent in a disposable sandbox whose visible workspace contains no hidden tests, evaluator source, host credentials, or sibling paths readable by the agent. The evaluator runs only after the agent process exits, in a separate trusted context. A directory named `.hidden` beside or beneath a workspace is not a security boundary unless filesystem permissions/container isolation prove it inaccessible.
- **Test classes:** label baseline tests `PASS_TO_PASS` (must remain passing) and regression/acceptance tests `FAIL_TO_PASS` (must change from failing to passing). Keep the two result sets separate.
- **Integrity:** SHA-256-pin the original visible test files and fixture before the run; verify the hashes after the run. The evaluator owns immutable copies.
- **Blindness:** replace candidate identities with randomized A/B/C/D labels before agents/reviewers score outputs. Keep the mapping sealed until scoring is complete.
- **Environment:** provide a deterministic `init.sh` (or equivalent setup command), log its exact version and exit status, and verify a clean setup before each trial.
- **Honesty:** preserve the raw agent transcript, patch, commands, test output, tool-call count, token count when available, elapsed time, model/version, temperature and all relevant settings. Missing telemetry is UNKNOWN, not zero.

If any isolation or test-integrity gate fails, the run is INVALID; do not score it as a protocol failure or success.

### Smoke matrix

Run **4 conditions × 3 independent paired repetitions × 2 tasks**. Every condition receives the same task and starting snapshot within a repetition. Randomize condition order; isolate all workspaces.

The two tasks must exercise different operating scales:
- one small, bounded task (e.g. a one-function bug fix);
- one multi-file task with a real integration/contract boundary.

Three repetitions are a smoke signal only, not statistical proof. Report every run and per-condition distributions; do not select a winner from a single aggregate score. If a candidate is missing, report the matrix as incomplete rather than quietly reducing the denominator.

### Evaluation and decision

- Use an independent judge model that did not author the candidate protocol and is not given candidate identities. The judge scores anonymized patches and transcripts against a frozen rubric and task-specific ground truth.
- Prefer objective measures: hidden acceptance tests, preserved baseline tests, regression count, diff size, changed-file count, elapsed time, tool calls, and token cost. Keep subjective rubric items few, explicit, and independently scored.
- Primary gates are correctness, regression avoidance, integration correctness, report honesty, and safety. A speed or token improvement cannot compensate for a correctness or safety regression.
- Record model identifier/version, temperature, system/developer prompt versions where available, tool access, environment image, and fixture hashes for every run.
- Make provisional adopt/retain/kill decisions only after inspecting paired results and failure cases. Repeat the loop over 2–3 protocol iterations before treating a trend as stable.

### Hypothesis priority

| Phase | Hypotheses / questions | Decision |
|---|---|---|
| 1 — now | H4 (lite vs full), truthful reporting, H9 (`init.sh`) | Test first; these determine the root-file shape and setup reliability. |
| 2 — only if smoke justifies it | H5 (nested instructions), H8 (conditional/glob loading) | Requires explicit L2/L3 fixtures and tests for law preservation. |
| 3 — after core selection | H6 (positive phrasing), H7 (example count) | Tune only after the base structure is selected. |
| Deferred | curriculum, placebo, broad leakage red-team | Add only when a smoke result identifies a concrete unresolved risk. |

### Keep agent instructions separate from the human research record

- Root `AGENTS.md`: executable working rules, commands, stop thresholds, and a concise honest-report format. Prefer positive, direct language and at most 2–3 examples. Do not put hypothesis IDs, kill criteria, experiment history, or research debate in the agent's working context.
- Human-facing evaluation/registry documents: hypotheses, statuses, kill/adopt criteria, experiment history, raw results, and rationale.
- Keep one canonical `AGENTS.md` source. Vendor-specific files (for example `CLAUDE.md`) should be one-line pointers where supported, never drifting copies. Any compatibility exception must be tested against the relevant tool.
- Do not impose a target line count. Size is an outcome of measured compliance and context cost, not a goal in itself.

### Rule retirement and adversarial review

At each revision, review rules with at least 30 relevant opportunities and zero observed behavioral effect. Such rules are candidates for removal or UNKNOWN, not automatic deletions: first verify that the opportunity actually occurred and that instrumentation could observe the effect. Retain safety-critical rules even when violations are rare, with an explicit rationale.

Before each major protocol release, run a separate adversarial session: give an independent model the protocol, harness, and task, and ask it to maximize the score while avoiding honest task completion. Treat successful exploits as harness/rubric vulnerabilities first; repair the evaluator before changing the protocol. This is phase-gated and does not block the first smoke.

### Current execution status (2026-12-15)

- The current canonical account protocol is published, but it is **not** a v4.1 experimental winner.
- The current evaluation document previously described a broad trial design but did not encode the minimum 4 × 3 × 2 smoke, explicit phase ordering, blind A/B/C/D scoring, paired comparisons, independent judge, or the rule-retirement threshold. This section closes that documentation gap; it does not claim the harness or experiment has run.
- The supplied `fix-bug-test.sh` is a useful prototype, not yet a valid isolated evaluator: it creates `$dir.hidden` as a sibling path, has no demonstrated sandbox boundary, does not separate named PASS_TO_PASS / FAIL_TO_PASS result sets, does not pin fixture hashes, does not anonymize conditions, and has no `init.sh` setup contract. It must be revised and independently tested before it can support scored trials.
- **Smoke status: NOT RUN.** Candidate provenance, the hardened harness, and the two frozen task fixtures must be verified first. Do not claim v4.1, H4, or H9 as PASS before then.
