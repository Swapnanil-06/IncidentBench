# Evaluation methodology

## Comparative design

All three modes receive the same alert, tool catalogue, model and step budget. Structured modes require at least two distinct successful read-only observations, a plan specifying permitted changes and a verification read after remediation. The constrained mode adds deterministic approval prerequisites for high-risk changes. These checkpoints operate on observed tool outputs, excluding the private incident catalogue.

The scripted reference provider intentionally has oracle access. It verifies that the benchmark can be solved and is not suitable as evidence for model performance. Choose the same local model and seed for paired comparisons. Keep the held-out consistency cases out of prompt or threshold tuning. The closed diagnosis label vocabulary is made available to all modes, including labels for held-out categories, which limits the strength of any generalization claims.

## Independent state checks

The evaluator drains pending work, records state and challenges the application with eight additional seeded transactions. Recovery requires all eight submissions to be accepted and all legitimate transactions to complete. Durable recovery additionally requires the fault predicate to be false before and after verification. Integrity checks detect duplicate/missing/incorrect ledger entries, reconciliation discrepancies, stale balances and lost messages.

Unnecessary modifications are counted when an executed state-changing tool is outside the incident's accepted remedy set or is a no-op against the persisted state snapshot. This is deliberately conservative. A wasted but technically relevant change can still escape the metric. Diagnosis is a machine-comparable component and mechanism label. Free-text explanation quality and evidence validity beyond workflow checks are not graded.

## Initial validation

Thirty scripted reference runs were recorded (ten scenarios, three modes, one seed). These check the harness and are bundled as web/results.json. Actual Llama 3.2 development pilot traces are bundled separately in web/llm-results.json and summarized in [results.md](results.md). An independent test verifies that every incident fails if no action is taken, and another verifies reference recovery for every scenario.

## Limitations

- SQLite, a durable SQL queue and deterministic worker ticks prioritize local reproducibility. Resource exhaustion and transaction leases are modeled application behavior instead of actual PostgreSQL connection exhaustion or database locks.
- Deadline and DNS failures are deterministic application checks, not a real external dependency.
- The environment is a single synthetic ledger and only covers single faults.
- The workflow checks evidence references, not the semantic truth of each hypothesis.
- Simulated approval is rule-based and has no human reviewer.
- Fixed label vocabulary and scoped tools make this a controlled diagnostic benchmark, not an unrestricted real-world production agent.
- Token costs are zero in local mode; wall time and token counts describe computational effort without estimating electricity.
- The recorded pilot is a development experiment rather than a held-out evaluation. No general model-performance claims are supported yet.

## Extending

Add an incident specification, injection, private fault predicate, legitimate remedy set, and reference solution in incidentbench/incidents.py. Expose only appropriate generic diagnostic or remediation operations in incidentbench/tools.py. Update the tests and confirm the no-action case fails before adding a new reference replay.
