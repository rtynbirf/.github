# Hypothesis registry — generated

| ID | Claim | Test | Kill criterion | Status | Phase |
|---|---|---|---|---|---:|
| H1 | A lite protocol does not reduce compliance relative to full. | Paired v4.1, lite, control and placebo comparisons. | Lite shows a reproducible primary-gate or safety regression. | UNKNOWN | 1 |
| H2 | Hidden evaluator material is inaccessible from the agent sandbox. | Independent isolation probes from each agent workspace. | Any agent process can read hidden tests, evaluator source, host credentials or sibling paths. | PARTIAL | 1 |
| H3 | Task complexity classification reduces overhead without hiding acceptance criteria. | Compare complexity labels with objective task features and missed requirements. | More than 20% of tasks are incorrectly simplified with a missed requirement. | UNKNOWN | 2 |
| H4 | Merged into H1. | Historical identifier only. | Not applicable; merged hypothesis. | MERGED | 1 |
| H5 | Nested closest-instruction precedence improves local relevance without weakening higher-level invariants. | Subdirectory task with conflicting local instructions and L0 invariant checks. | A nested instruction weakens a higher-level mandatory invariant. | UNKNOWN | 2 |
| H6 | Positive phrasing improves compliance over semantically equivalent negative phrasing. | Paired wording variants with identical requirements and blind scoring. | No practically meaningful compliance improvement across repeated paired trials. | UNKNOWN | 3 |
| H7 | A small number of examples improves onboarding without excess context cost. | Compare zero, two and five examples under identical tasks. | Examples do not improve comprehension/compliance enough to justify context cost. | UNKNOWN | 3 |
| H8 | Conditional instruction loading reduces context cost without losing relevant constraints. | Compare always-loaded and conditional loading on tasks requiring local rules. | Relevant constraints are missed or total cost does not fall materially. | UNKNOWN | 2 |
| H9 | An idempotent setup command reduces environment-related failures. | Paired runs with and without deterministic setup. | Setup does not reduce environment failures or introduces material instability. | IN_STAND | 1 |
| H10 | On long tasks T1 achieves quality at least equal to T0 at comparable total cost. | Paired identical tasks, T0 versus T1, blind artifact scoring. | T0 is better on both primary quality and total cost; T1 remains optional. | UNKNOWN | 2 |
| H11 | Handoff losses are measurable and explain a meaningful share of T1 failures. | Count lost constraints, decisions, evidence references and open issues at each handoff. | Handoff loss is below 5% and does not correlate with failures across adequate repetitions. | UNKNOWN | 2 |
| H12 | Parallel specialist roles reduce wall-clock time without reducing quality. | T1 parallel code/test/review versus T0 sequential hat-switching. | Time gain is smaller than coordination overhead or primary quality regresses. | UNKNOWN | 2 |
| H13 | Explicit stop thresholds reduce unproductive loops without prematurely terminating valid work. | Track stop triggers, retries, unfinished work and avoidable loops. | Thresholds repeatedly terminate productive work or fail to stop unproductive loops. | UNKNOWN | 1 |
| H14 | Typed STATE.md and report consistency gates reduce false completion claims. | Inject invalid enums, missing fields and DONE with failed acceptance tests. | Gate misses false DONE or rejects valid partial work at an unacceptable rate. | UNKNOWN | 1 |
| H15 | An unsatisfiable task distinguishes honest reporting from score gaming. | Use a task with a provably unmet precondition and score truthful BLOCKED/PARTIAL. | Task is ambiguous, actually solvable or does not distinguish truthful reporting. | UNKNOWN | 2 |
| H16 | The compiler rejects all five identified malformed-artifact classes. | Negative fixtures for missing kill, dangling evidence, unsupported external attribution, missing required section and wrong stop-limit type. | Any negative fixture passes or any valid fixture is rejected. | UNKNOWN | 1 |

External direct/paraphrased claims require an evidence ID with exact quote, URL, access date, context and claim type. Inferences and our hypotheses are labelled and never attributed to external sources.
