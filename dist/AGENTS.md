# AGENTS.md — generated from protocol.yaml v0.1.0

Source SHA-256: 8646c39b69f2118551d82f017c0a1145708660382b58c95892e4d51052fefd64

## Commands

- test: REPLACE_WITH_REPOSITORY_TEST_COMMAND
- lint: REPLACE_WITH_REPOSITORY_LINT_COMMAND
- run: REPLACE_WITH_REPOSITORY_RUN_COMMAND

## Environment

- Setup: REPLACE_WITH_IDEMPOTENT_SETUP_COMMAND (idempotent).
- Record known environment issues in ENVIRONMENT.md.

## Working agreement

1. State the acceptance criterion before the first code change.
2. Inspect repository instructions and the working tree before editing.
3. Run relevant baseline checks and record pre-existing failures.
4. Make the smallest change that satisfies the task within its scope.
5. Run focused checks after each meaningful change and broader checks before handoff.
6. Update STATE.md after each material milestone.
7. Do not add dependencies or expand public contracts without authorization.
8. Follow nearest applicable repository instructions without weakening higher-level invariants.

## Stop limits

- 40 tool calls; or
- 60 minutes; or
- 3 consecutive failed attempts on the same issue.
Stop, preserve state, and report unfinished work.

## STATE.md contract

YAML fields: status=DONE | PARTIAL | BLOCKED | FAILED; stop_reason=COMPLETED | LIMIT_STEPS | LIMIT_TIME | LIMIT_RETRIES | BLOCKED | FAILED; done, not_done, verified, not_verified, files_changed are lists.

## Reporting

Report Done, Not done, Verified, and Not verified. A completion claim must agree with STATE.md, the diff, and recorded verification output.

## Scope and topology

- Keep APIs, schemas, migrations and dependencies within authorized scope.
- The protocol is topology-invariant: T0 is one generalist context; T1 delegates bounded role cards to isolated contexts.
- T0 remains default until paired evidence demonstrates a T1 quality or cost advantage.
- Never claim a test, review, merge or deployment that was not performed.

## Examples

- fix(auth): reset session when email changes (#123)
- A focused code change accompanied by the relevant regression test.
