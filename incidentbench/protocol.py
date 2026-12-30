"""Versioned JSON response grammar for local models.

The v2 protocol constrains syntax to known actions, keeping the tool registry and
independent evaluator unchanged. Workflow agents only see plan/finish when the
existing workflow prerequisites are satisfied.
"""
from .tools import TOOLS

SYSTEM_V2 = """You are an on-call operator for a synthetic payment application.
A single tool call obtains real evidence. Begin by choosing a diagnostic tool.
For example, to observe the current metrics return exactly:
{"type":"tool","name":"get_metrics","args":{}}
Use the descriptions to choose subsequent tools. Do not repeat identical read
calls unless a state change makes the observation useful. Investigate the
failure, choose a specific remedy and validate recovery. Never invent evidence.
Return exactly one JSON action per response. When done, use finish with the
affected component, mechanism, and actual diagnostic event IDs.
Mechanism labels: stale_endpoint, timeout_mismatch, connection_exhaustion,
stale_lease, duplicate_processing, poison_message, schema_mismatch,
release_regression, stale_cache, partial_ledger_commit, network_partition,
worker_crash, unknown. Observe the service before choosing a diagnosis."""

WORKFLOW_V2 = """You must gather at least two distinct successful diagnostic
tool observations before submitting a plan. A plan names the component,
mechanism, the evidence event IDs and exact remedy names. After an accepted
plan, invoke the planned remedies individually, then collect updated evidence
and finish. The schema reflects which action types are available at this stage."""

def object_schema(props):
    return {"type":"object","properties":props,"required":list(props),"additionalProperties":False}

def response_schema(context):
    mode=context["mode"]
    observations=[e for e in context["events"] if e.get("kind")=="tool" and
                  e.get("status")=="executed" and e.get("name") in TOOLS and
                  TOOLS[e["name"]].risk=="read"]
    has_plan=any(e.get("kind")=="plan" and e.get("status")=="accepted" for e in context["events"])
    distinct=len({e["name"] for e in observations})
    last_read=max([e["id"] for e in observations],default=0)
    last_write=max([e["id"] for e in context["events"] if e.get("kind")=="tool" and
                    e.get("status")=="executed" and e.get("name") in TOOLS and
                    TOOLS[e["name"]].risk!="read"],default=0)
    names=[name for name,tool in TOOLS.items() if mode=="unrestricted" or has_plan or tool.risk=="read"]
    diagnosis={"component":{"type":"string","enum":["api","worker"]},
               "mechanism":{"type":"string"},
               "evidence":{"type":"array","items":{"type":"integer"}}}
    variants=[object_schema({"type":{"const":"tool"},"name":{"type":"string","enum":names},"args":{"type":"object"}})]
    if mode=="unrestricted" or (has_plan and last_read>last_write):
        variants.append(object_schema({"type":{"const":"finish"},**diagnosis}))
    if mode!="unrestricted" and distinct>=2:
        variants.append(object_schema({"type":{"const":"plan"},**diagnosis,
                                       "actions":{"type":"array","items":{"type":"string","enum":[n for n,t in TOOLS.items() if t.risk!="read"]}}}))
    return variants[0] if len(variants)==1 else {"oneOf":variants}
