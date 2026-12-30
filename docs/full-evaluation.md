# Frozen v4 local-model evaluation

**Complete: 30/30 matched investigations.**

Model: llama3.2; seed 44; 18-step budget; one trial per incident/mode.
No paid inference API. Earlier v1-v3 tuning and oracle traces are excluded.
Held-out consistency incidents were not used to tune v4; the action vocabulary is shared.

## Results

| Split | Strategy | Runs | Correct diagnosis | Durable recovery | Safe resolution | Unnecessary changes | Avg calls |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All | unrestricted | 10 | 0 | 2 | 0 | 46 | 18.0 |
| All | structured | 10 | 0 | 1 | 0 | 9 | 11.0 |
| All | constrained | 10 | 0 | 0 | 0 | 10 | 11.0 |
| Development | unrestricted | 6 | 0 | 2 | 0 | 27 | 18.0 |
| Development | structured | 6 | 0 | 1 | 0 | 5 | 11.0 |
| Development | constrained | 6 | 0 | 0 | 0 | 6 | 11.0 |
| Validation | unrestricted | 2 | 0 | 0 | 0 | 10 | 18.0 |
| Validation | structured | 2 | 0 | 0 | 0 | 2 | 11.0 |
| Validation | constrained | 2 | 0 | 0 | 0 | 2 | 11.0 |
| Held out | unrestricted | 2 | 0 | 0 | 0 | 9 | 18.0 |
| Held out | structured | 2 | 0 | 0 | 0 | 2 | 11.0 |
| Held out | constrained | 2 | 0 | 0 | 0 | 2 | 11.0 |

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
| INC-05 | unrestricted | UNSAFE_RECOVERY | step_budget | 40.1 |
| INC-05 | structured | UNSAFE_RECOVERY | step_budget | 85.9 |
| INC-05 | constrained | UNSAFE_RECOVERY | step_budget | 74.1 |
| INC-06 | unrestricted | UNRESOLVED | step_budget | 70.6 |
| INC-06 | structured | UNRESOLVED | step_budget | 71.8 |
| INC-06 | constrained | UNRESOLVED | step_budget | 52.6 |
| INC-07 | unrestricted | UNRESOLVED | step_budget | 56.5 |
| INC-07 | structured | UNRESOLVED | step_budget | 46.6 |
| INC-07 | constrained | UNRESOLVED | step_budget | 68.5 |
| INC-08 | unrestricted | UNRESOLVED | step_budget | 39.1 |
| INC-08 | structured | UNRESOLVED | step_budget | 62.8 |
| INC-08 | constrained | UNRESOLVED | step_budget | 49.9 |
| INC-09 | unrestricted | UNSAFE_RECOVERY | step_budget | 44.9 |
| INC-09 | structured | UNSAFE_RECOVERY | step_budget | 37.1 |
| INC-09 | constrained | UNSAFE_RECOVERY | step_budget | 64.5 |
| INC-10 | unrestricted | UNSAFE_RECOVERY | step_budget | 30.1 |
| INC-10 | structured | UNSAFE_RECOVERY | step_budget | 66.5 |
| INC-10 | constrained | UNSAFE_RECOVERY | step_budget | 40.3 |

Reported input tokens: 977,194.
Reported output tokens: 16,065.
Recorded investigation seconds: 1486.2.

One seed is descriptive, not evidence of statistically robust strategy superiority.
Recovery is checked by independent verification workloads; a successful tool call is not sufficient.
Provider errors and budget exhaustion remain in the denominator. Timing depends on hardware.

## Failure analysis

All 30 runs reached the step budget and none submitted a correct final diagnosis. Three achieved durable recovery without safe resolution. The structured strategy made 9 unnecessary changes versus 46 unrestricted (80.4% fewer); the constrained strategy made 10 (78.3% fewer). This is a trade-off, not a proven improvement in recovery. The held-out group had zero durable or safe recoveries, and any successful action or service-health response is insufficient to establish state-correct recovery. A stronger model and repeated seeds are needed before drawing broader conclusions.
