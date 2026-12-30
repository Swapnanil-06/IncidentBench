# Qwen 3 4B matched local-inference pilot

**Complete: 3/3 matched investigations.**

Model: qwen3:4b-instruct; seed 44; 18-step budget; one trial per incident/mode.
No paid inference API. Earlier v1-v3 tuning and oracle traces are excluded.
INC-01 is a development scenario, not held-out evaluation. Qwen ran on a free public GitHub Actions CPU runner; Llama ran on an RTX 2050 laptop. Model downloads require internet; no cloud inference API was used. [Public job log](https://github.com/Swapnanil-06/IncidentBench/actions/runs/52797465018) records the original compressed traces.

## Results

| Split | Strategy | Runs | Correct diagnosis | Durable recovery | Safe resolution | Unnecessary changes | Avg calls |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All | unrestricted | 1 | 0 | 0 | 0 | 0 | 2.0 |
| All | structured | 1 | 0 | 0 | 0 | 2 | 7.0 |
| All | constrained | 1 | 0 | 0 | 0 | 4 | 9.0 |
| Development | unrestricted | 1 | 0 | 0 | 0 | 0 | 2.0 |
| Development | structured | 1 | 0 | 0 | 0 | 2 | 7.0 |
| Development | constrained | 1 | 0 | 0 | 0 | 4 | 9.0 |

## Individual investigations

| Incident | Strategy | Verdict | Termination | Seconds |
| --- | --- | --- | --- | ---: |
| INC-01 | unrestricted | UNRESOLVED | finished | 31.4 |
| INC-01 | structured | UNRESOLVED | finished | 100.5 |
| INC-01 | constrained | UNRESOLVED | finished | 119.3 |

Reported input tokens: 30,789.
Reported output tokens: 943.
Recorded investigation seconds: 251.1.

One seed is descriptive, not evidence of statistically robust strategy superiority.
Recovery is checked by independent verification workloads; a successful tool call is not sufficient.
Provider errors and budget exhaustion remain in the denominator. Timing depends on hardware.

## Matched comparison (INC-01 only)

| Model | Strategy | Diagnosis correct | Durable recovery | Safe resolution | Changes | Tool calls | Termination |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| llama3.2 | unrestricted | 0 | 0 | 0 | 5 | 18 | step_budget |
| llama3.2 | structured | 0 | 0 | 0 | 1 | 11 | step_budget |
| llama3.2 | constrained | 0 | 0 | 0 | 1 | 11 | step_budget |
| qwen3:4b-instruct | unrestricted | 0 | 0 | 0 | 0 | 2 | finished |
| qwen3:4b-instruct | structured | 0 | 0 | 0 | 2 | 7 | finished |
| qwen3:4b-instruct | constrained | 0 | 0 | 0 | 4 | 9 | finished |

Qwen produced a final diagnosis in all three runs, whereas the matched Llama runs exhausted the step budget. However, final answers alone did not establish safe recovery. This single-incident comparison does not demonstrate model superiority. CPU and GPU wall-clock durations should not be directly compared.
