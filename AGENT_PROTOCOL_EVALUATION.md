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
