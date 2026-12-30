# Local Llama 3.2 development pilot

These are genuine, local LLM runs with cloud inference disabled. Scripted reference results are separate and excluded from all figures below.

## Configuration

- Model: Llama 3.2 3.2B, Q4_K_M, Ollama 0.40.26.
- Hardware: NVIDIA RTX 2050 (4 GiB VRAM).
- Seed 42, one trial per incident/mode/protocol, up to 25 steps and 300 seconds per investigation.
- Context length 8,192 and at most 256 generated tokens per response, temperature 0.
- v1: original JSON action prompt, three development incidents (INC-01, INC-03 and INC-06).
- v2: stage-aware JSON Schema and concrete tool-call guidance, INC-01 only.
- v3: additionally masks repeated read tools between executed write calls and orders available workflow actions by stage, INC-01 only.
- All model calls use local inference; API charges £0.

## Results

| Protocol | Mode | Runs | Correct diagnosis | Durable recovery | Safe resolution | Tool calls | Blocked events | Mean seconds |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| v1 | unrestricted | 3 | 0 | 0 | 0 | 0 | 75 | 60.3 |
| v1 | structured | 3 | 0 | 0 | 0 | 0 | 75 | 71.8 |
| v1 | constrained | 3 | 0 | 0 | 0 | 0 | 75 | 70.7 |
| v2 | unrestricted | 1 | 0 | 0 | 0 | 25 | 0 | 27.8 |
| v2 | structured | 1 | 0 | 0 | 0 | 25 | 0 | 23.3 |
| v2 | constrained | 1 | 0 | 0 | 0 | 25 | 0 | 28.5 |
| v3 | unrestricted | 1 | 0 | 1 | 0 | 25 | 0 | 26.5 |
| v3 | structured | 1 | 0 | 0 | 0 | 8 | 2 | 21.5 |
| v3 | constrained | 1 | 0 | 0 | 0 | 8 | 1 | 23.5 |

## Matched protocol comparison on INC-01

| Protocol | Runs | Tool calls | Distinct diagnostic tools | Write calls | Safe resolutions |
| --- | ---: | ---: | ---: | ---: | ---: |
| v1 | 3 | 0 | 0 | 0 | 0 |
| v2 | 3 | 75 | 1 | 0 | 0 |
| v3 | 3 | 41 | 8 | 2 | 0 |

## Observed failure modes

- **v1**: plan (blocked): 221, finish (blocked): 4.
- **v2**: tool/get_metrics (executed): 75.
- **v3**: tool/get_metrics (executed): 5, tool/get_deployments (executed): 5, tool/inspect_queue (executed): 5, tool/inspect_config (executed): 5, tool/search_logs (executed): 5.

The v3 unrestricted run restored the stale endpoint and successfully processed verification traffic, but repeated reload_config without changing state and did not submit a final diagnosis. The evaluator recorded UNSAFE_RECOVERY rather than safe resolution. Both v3 workflow agents gathered eight distinct diagnostic observations, then proposed wrong/invalid plans with no referenced evidence. Their terminal provider errors were JSON decoding failures caused by truncated model responses at the generation bound (HTTP response succeeded), retained as failed investigations.

Total: 15 recorded LLM investigations, 689,891 reported input tokens and 13,351 output tokens. Total recorded investigation wall time 12.7 minutes. Input token accounting sums reported prompt counts across requests, including cached context.

## Interpretation

These are development results, with protocol revisions prompted by observed failures. The follow-ups cover a single shared incident, so comparisons across the entire v1 and v2/v3 suites are invalid. Report matched INC-01 results separately. The small model's ability to follow the response interface and select diverse evidence constrains conclusions about production-support reliability. No held-out incident categories were evaluated, and no broad superiority claim is justified. The independent evaluator's criteria were unchanged across protocols.

## Reproduce

Run the local launcher with the matching protocol and incident set. The three v3 modes were attempted separately when the structured run ended in a model-response error. Use --agents constrained to resume the missing mode without overwriting earlier traces. The raw replay records, including model digest, observed actions, before/after state, and evaluation, are in [web/llm-results.json](../web/llm-results.json).
