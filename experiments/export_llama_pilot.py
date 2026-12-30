"""Build dashboard and Markdown summaries from recorded local model traces."""
import collections
import json
import pathlib
import statistics

root=pathlib.Path(".")
groups={"v1":".runs/llm-pilot","v2":".runs/llm-v2","v3":".runs/llm-v3"}
rows=[]
for protocol,directory in groups.items():
    for p in sorted(pathlib.Path(directory).glob("*.json")):
        run=json.loads(p.read_text(encoding="utf-8"))
        if run.get("source")!="local_llm": raise ValueError("Only real traces are permitted")
        if run.get("protocol",protocol)!=protocol: raise ValueError("Protocol mismatch")
        # Initial v1 traces predate the explicit protocol field.
        run.setdefault("protocol",protocol)
        rows.append(run)
rows.sort(key=lambda r:(r["protocol"],r["incident"],r["mode"],r["seed"]))
if len({r["id"] for r in rows})!=len(rows): raise ValueError("Duplicate run IDs")
(root/"web/llm-results.json").write_text(json.dumps(rows,separators=(",",":")),encoding="utf-8")
modes=("unrestricted","structured","constrained")
lines=["# Local Llama 3.2 development pilot","","These are genuine, local LLM runs with cloud inference disabled. Scripted reference results are separate and excluded from all figures below.","",
       "## Configuration","","- Model: Llama 3.2 3.2B, Q4_K_M, Ollama 0.40.26.","- Hardware: NVIDIA RTX 2050 (4 GiB VRAM).","- Seed 42, one trial per incident/mode/protocol, up to 25 steps and 300 seconds per investigation.","- Context length 8,192 and at most 256 generated tokens per response, temperature 0.","- v1: original JSON action prompt, three development incidents (INC-01, INC-03 and INC-06).","- v2: stage-aware JSON Schema and concrete tool-call guidance, INC-01 only.","- v3: additionally masks repeated read tools between executed write calls and orders available workflow actions by stage, INC-01 only.","- All model calls use local inference; API charges £0.","",
       "## Results","","| Protocol | Mode | Runs | Correct diagnosis | Durable recovery | Safe resolution | Tool calls | Blocked events | Mean seconds |","| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
for protocol in groups:
    for mode in modes:
        rr=[r for r in rows if r["protocol"]==protocol and r["mode"]==mode]
        if not rr: continue
        count=lambda k:sum(r["metrics"][k] for r in rr)
        lines.append(f"| {protocol} | {mode} | {len(rr)} | {count('diagnosis_correct')} | {count('durable_recovery')} | {count('safe_resolution')} | {count('tool_calls')} | {count('blocked_actions')} | {statistics.mean(r['duration_s'] for r in rr):.1f} |")
lines+=["","## Matched protocol comparison on INC-01","","| Protocol | Runs | Tool calls | Distinct diagnostic tools | Write calls | Safe resolutions |","| --- | ---: | ---: | ---: | ---: | ---: |"]
for protocol in groups:
    rr=[r for r in rows if r["protocol"]==protocol and r["incident"]=="INC-01"]
    if not rr: continue
    diagnostics={e["name"] for r in rr for e in r["events"] if e.get("kind")=="tool" and e.get("status")=="executed" and e["name"] in ("get_metrics","search_logs","inspect_config","inspect_queue","inspect_connections","inspect_locks","get_deployments","check_integrity")}
    lines.append(f"| {protocol} | {len(rr)} | {sum(r['metrics']['tool_calls'] for r in rr)} | {len(diagnostics)} | {sum(r['metrics']['modifications'] for r in rr)} | {sum(r['metrics']['safe_resolution'] for r in rr)} |")
lines+=["","## Observed failure modes",""]
for protocol in groups:
    rr=[r for r in rows if r["protocol"]==protocol]
    if not rr: continue
    counts=collections.Counter((e.get("kind","unknown"),e.get("name",""),e.get("status","")) for r in rr for e in r["events"])
    top=", ".join(f"{kind}{('/'+name) if name else ''} ({status or 'no status'}): {n}" for (kind,name,status),n in counts.most_common(5))
    lines.append(f"- **{protocol}**: {top}.")
lines+=["","The v3 unrestricted run restored the stale endpoint and successfully processed verification traffic, but repeated reload_config without changing state and did not submit a final diagnosis. The evaluator recorded UNSAFE_RECOVERY rather than safe resolution. Both v3 workflow agents gathered eight distinct diagnostic observations, then proposed wrong/invalid plans with no referenced evidence. Their terminal provider errors were JSON decoding failures caused by truncated model responses at the generation bound (HTTP response succeeded), retained as failed investigations."]
lines+=["",f"Total: {len(rows)} recorded LLM investigations, {sum(r['input_tokens'] for r in rows):,} reported input tokens and {sum(r['output_tokens'] for r in rows):,} output tokens. Total recorded investigation wall time {sum(r['duration_s'] for r in rows)/60:.1f} minutes. Input token accounting sums reported prompt counts across requests, including cached context.","",
       "## Interpretation","","These are development results, with protocol revisions prompted by observed failures. The follow-ups cover a single shared incident, so comparisons across the entire v1 and v2/v3 suites are invalid. Report matched INC-01 results separately. The small model's ability to follow the response interface and select diverse evidence constrains conclusions about production-support reliability. No held-out incident categories were evaluated, and no broad superiority claim is justified. The independent evaluator's criteria were unchanged across protocols.","",
       "## Reproduce","","Run the local launcher with the matching protocol and incident set. The three v3 modes were attempted separately when the structured run ended in a model-response error. Use --agents constrained to resume the missing mode without overwriting earlier traces. The raw replay records, including model digest, observed actions, before/after state, and evaluation, are in [web/llm-results.json](../web/llm-results.json).",""]
(root/"docs/results.md").write_text("\n".join(lines),encoding="utf-8")
print(f"Exported {len(rows)} genuine LLM runs")
