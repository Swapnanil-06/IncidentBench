"""Compact, typed action format for small local models (protocol v4).

The grammar is derived exclusively from the public tool registry and observed
events. The hidden incident specification and the evaluator are never inputs.
"""
from .protocol import object_schema
from .tools import TOOLS

MECHANISMS=sorted("stale_endpoint timeout_mismatch connection_exhaustion stale_lease duplicate_processing poison_message schema_mismatch release_regression stale_cache partial_ledger_commit network_partition worker_crash unknown".split())
SYSTEM_V4="""Investigate a synthetic payment service incident. Choose exactly one action
from the available response schema. Use actual tool outputs as evidence, diagnose
the mechanism, restore service safely, then finish. Read logs, metrics and other
relevant state. Avoid unnecessary writes. Use distinct evidence IDs from
successful read tools. If a plan needs one remedy, use action2=none.
After recovery, verify with a read and finish. Do not invent IDs or evidence.
Only use a remedy when the observations justify it."""
WORKFLOW_V4="""Before a write, gather at least three distinct diagnostic observations
and submit a plan with two distinct evidence IDs and up to two intended remedies.
After the plan is accepted, execute its remedies, then verify with a read and finish.
If a plan is rejected, correct the evidence or remedy selection."""

def choices(values):
    return {"enum":list(values)}

def schema(context):
    events=context["events"]; mode=context["mode"]
    reads=[e for e in events if e.get("kind")=="tool" and e.get("status")=="executed" and e.get("name") in TOOLS and TOOLS[e["name"]].risk=="read"]
    writes=[e for e in events if e.get("kind")=="tool" and e.get("status")=="executed" and e.get("name") in TOOLS and TOOLS[e["name"]].risk!="read"]
    plan=next((e for e in reversed(events) if e.get("kind")=="plan" and e.get("status")=="accepted"),None)
    last_write=max((e["id"] for e in writes),default=0)
    last_read=max((e["id"] for e in reads),default=0)
    seen={e["name"] for e in reads if e["id"]>last_write}
    # Do not offer a no-argument write twice. Parameterized tools may target different resources.
    performed={e["name"] for e in writes if not TOOLS[e["name"]].args}
    names=[n for n,t in TOOLS.items() if n not in seen and n not in performed and
           (t.risk=="read" or mode=="unrestricted" or (plan and n in plan["actions"]))]
    if plan:
        names.sort(key=lambda n: n not in plan["actions"])
    # Exact argument types, without guessing any values.
    types={int:"integer",str:"string",bool:"boolean"}
    variants=[]
    for name in names:
        args=object_schema({k:{"type":types[t]} for k,t in TOOLS[name].args.items()})
        variants.append(object_schema({"type":{"const":"tool"},"name":{"const":name},"args":args}))
    ids=[r["id"] for r in reads]
    diagnosis={"component":choices(["api","worker"]),"mechanism":choices(MECHANISMS),
               "evidence1":choices(ids or [0]),"evidence2":choices(ids or [0])}
    finish=object_schema({"type":{"const":"finish"},**diagnosis})
    if mode=="unrestricted" or (plan and last_write and last_read>last_write):
        if last_write and last_read>last_write: variants.insert(0,finish)
        else: variants.append(finish)
    if mode!="unrestricted" and len({r["name"] for r in reads})>=3 and (plan is None or last_read>plan["id"]):
        remedies=[n for n,t in TOOLS.items() if t.risk!="read" and n not in performed]
        if remedies:
            plan_variant=object_schema({"type":{"const":"plan"},**diagnosis,"action1":choices(remedies),"action2":choices(["none",*remedies])})
            if plan is None: variants.insert(0,plan_variant)
            else: variants.append(plan_variant)
    return variants[0] if len(variants)==1 else {"oneOf":variants}

def normalize(action):
    if action.get("type") in ("plan","finish"):
        action["evidence"]=[action.pop(k) for k in ("evidence1","evidence2") if k in action]
        if action["type"]=="plan":
            action["actions"]=list(dict.fromkeys(action.pop(k) for k in ("action1","action2") if k in action and action[k]!="none"))
            action.pop("action2",None)
    return action
