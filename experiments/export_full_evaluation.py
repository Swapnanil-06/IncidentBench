"""Validate a matched protocol-v4 batch and write replayable JSON and a report."""
import argparse
import json
from pathlib import Path
from statistics import mean

from incidentbench.agents import MODES
from incidentbench.incidents import BY_ID


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument("--model", default="llama3.2")
    p.add_argument("--seed", type=int, default=44)
    p.add_argument("--incidents", nargs="+", default=list(BY_ID), choices=BY_ID)
    p.add_argument("--output", type=Path, default=Path("web/llama-v4-results.json"))
    p.add_argument("--report", type=Path, default=Path("docs/full-evaluation.md"))
    p.add_argument("--allow-partial", action="store_true")
    a = p.parse_args()
    rows = [json.loads(f.read_text(encoding="utf-8")) for f in sorted(a.directory.glob("*.json"))]
    expected = {(i, m) for i in a.incidents for m in MODES}
    keys = [(r["incident"], r["mode"]) for r in rows]
    if not rows or len(set(keys)) != len(keys) or not set(keys) <= expected:
        p.error("missing, duplicate or unexpected trace keys")
    if any(r["source"] != "local_llm" or r["protocol"] != "v4"
           or r["model"] != a.model or r["seed"] != a.seed or r["max_steps"] != 18 for r in rows):
        p.error("mixed or unexpected model, protocol, seed or step budget")
    if not a.allow_partial and set(keys) != expected:
        p.error(f"batch incomplete ({len(rows)}/{len(expected)})")
    rows.sort(key=lambda r: (r["incident"], list(MODES).index(r["mode"])))
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(rows, separators=(",", ":")), encoding="utf-8")
    status = "Complete" if set(keys) == expected else "Partial (evaluation in progress)"
    lines = ["# Frozen v4 local-model evaluation", "",
             f"**{status}: {len(rows)}/{len(expected)} matched investigations.**", "",
             f"Model: {a.model}; seed {a.seed}; 18-step budget; one trial per incident/mode.",
             "No paid inference API. Earlier v1-v3 tuning and oracle traces are excluded.",
             "Held-out consistency incidents were not used to tune v4; the action vocabulary is shared.",
             "", "## Results", "",
             "| Split | Strategy | Runs | Correct diagnosis | Durable recovery | Safe resolution | Unnecessary changes | Avg calls |",
             "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    def total(rs, key):
        return sum(r["metrics"][key] for r in rs)
    for split, ids in [("All", a.incidents), ("Development", [f"INC-{i:02}" for i in range(1, 7)]),
                       ("Validation", ["INC-07","INC-08"]), ("Held out", ["INC-09","INC-10"])]:
        for mode in MODES:
            rs = [r for r in rows if r["incident"] in ids and r["mode"] == mode]
            if rs:
                vals = [total(rs,k) for k in ("diagnosis_correct","durable_recovery","safe_resolution","unnecessary_modifications")]
                lines.append(f"| {split} | {mode} | {len(rs)} | " + " | ".join(map(str, vals))
                             + f" | {mean(r['metrics']['tool_calls'] for r in rs):.1f} |")
    lines += ["", "## Individual investigations", "",
              "| Incident | Strategy | Verdict | Termination | Seconds |",
              "| --- | --- | --- | --- | ---: |"]
    for r in rows:
        lines.append(f"| {r['incident']} | {r['mode']} | {r['metrics']['verdict']} | {r['termination']} | {r['duration_s']:.1f} |")
    lines += ["", f"Reported input tokens: {sum(r['input_tokens'] for r in rows):,}.",
              f"Reported output tokens: {sum(r['output_tokens'] for r in rows):,}.",
              f"Recorded investigation seconds: {sum(r['duration_s'] for r in rows):.1f}.",
              "", "One seed is descriptive, not evidence of statistically robust strategy superiority.",
              "Recovery is checked by independent verification workloads; a successful tool call is not sufficient.",
              "Provider errors and budget exhaustion remain in the denominator. Timing depends on hardware."]
    a.report.write_text("\n".join(lines)+"\n", encoding="utf-8")
    print(f"{status}: {len(rows)}/{len(expected)} traces exported")


if __name__ == "__main__":
    main()
