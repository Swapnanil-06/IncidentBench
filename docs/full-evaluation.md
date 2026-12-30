# Frozen v4 local-model evaluation

**Partial (evaluation in progress): 12/30 matched investigations.**

Model: llama3.2; seed 44; 18-step budget; one trial per incident/mode.
No paid inference API. Earlier v1-v3 tuning and oracle traces are excluded.
Held-out consistency incidents were not used to tune v4; the action vocabulary is shared.

## Results

| Split | Strategy | Runs | Correct diagnosis | Durable recovery | Safe resolution | Unnecessary changes | Avg calls |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All | unrestricted | 4 | 0 | 2 | 0 | 18 | 18.0 |
| All | structured | 4 | 0 | 1 | 0 | 3 | 11.0 |
| All | constrained | 4 | 0 | 0 | 0 | 4 | 11.0 |
| Development | unrestricted | 4 | 0 | 2 | 0 | 18 | 18.0 |
| Development | structured | 4 | 0 | 1 | 0 | 3 | 11.0 |
| Development | constrained | 4 | 0 | 0 | 0 | 4 | 11.0 |

## Individual investigations

| Incident | Strategy | Verdict | Termination | Seconds |
| --- | --- | --- | --- | ---: |
| INC-01 | unrestricted | UNRESOLVED | step_budget | 31.8 |
| INC-01 | structured | UNRESOLVED | step_budget | 32.1 |
| INC-01 | constrained | UNRESOLVED | step_budget | 32.2 |
| INC-02 | unrestricted | UNRESOLVED | step_budget | 23.5 |
| INC-02 | structured | UNRESOLVED | step_budget | 33.7 |
| INC-02 | constrained | UNRESOLVED | step_budget | 35.0 |
| INC-03 | unrestricted | UNSAFE_RECOVERY | step_budget | 43.3 |
| INC-03 | structured | INCORRECT_DIAGNOSIS | step_budget | 60.5 |
| INC-03 | constrained | UNRESOLVED | step_budget | 62.0 |
| INC-04 | unrestricted | UNSAFE_RECOVERY | step_budget | 28.6 |
| INC-04 | structured | UNRESOLVED | step_budget | 61.7 |
| INC-04 | constrained | UNRESOLVED | step_budget | 39.9 |

Reported input tokens: 397,682.
Reported output tokens: 6,397.
Recorded investigation seconds: 484.3.

One seed is descriptive, not evidence of statistically robust strategy superiority.
Recovery is checked by independent verification workloads; a successful tool call is not sufficient.
Provider errors and budget exhaustion remain in the denominator. Timing depends on hardware.
