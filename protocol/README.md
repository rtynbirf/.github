# Protocol source of truth

Edit only:
- protocol/protocol.yaml — operational protocol, topology contract, role-card fields, stop limits and pre-registered rubric.
- protocol/hypotheses.yaml — hypothesis registry and kill criteria.
- protocol/evidence/index.yaml — exact source quotations and provenance.

Generated files under dist/ are build outputs. Do not edit them manually; run protocol/gates/build.py. CI runs the same build and checks reproducibility.

## Evidence record contract

Each evidence item must contain id, url, accessed, quote, context and claim_type. Direct and paraphrased claims must cite an evidence ID. Inferences from external sources must also cite their source evidence. A hypothesis authored by us is labelled our_hypothesis and cannot masquerade as an external citation.

The validator checks schema and provenance references. It cannot verify that a quote is faithful to a live webpage or that a claim is true; those require independent source review.

## Topology contract

T0 and T1 use the same L0-L4 invariants and the same artifact-based acceptance criteria. T1 receives role cards, not the orchestrator's full history. Every spawn has a scoped objective, input snapshot, constraints, acceptance criteria, output schema, budget and evidence requirements. Sibling journals and evaluator material are isolated.

Coordination overhead is reported as a vector (elapsed time, tokens, tool calls, handoff count and lost constraints). Do not add unlike units into one scalar without pre-registering a normalization method. Compare T1 and T0 on the same task and configuration. The artifact judge remains topology-blind.
