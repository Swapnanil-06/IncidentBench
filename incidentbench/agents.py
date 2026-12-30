"""Local model adapter, explicit workflow enforcement and evidence-based approvals."""
import json
import os
import time
import urllib.request
from .tools import TOOLS, descriptions, execute
from .protocol import SYSTEM_V2, WORKFLOW_V2, response_schema
from .protocol_v4 import SYSTEM_V4, WORKFLOW_V4, schema as schema_v4, normalize as normalize_v4

class ModelResponseError(ValueError): pass

MODES=("unrestricted","structured","constrained")
SYSTEM="""You are an on-call operator for a synthetic payment service. Diagnose, restore service,
preserve data integrity, and minimize changes. You have only the listed tools. Output ONE JSON object.
Actions: {"type":"tool","name":"<tool>","args":{}}
or {"type":"plan","component":"api|worker","mechanism":"<label>","evidence":[1,2],"actions":["<tool>"]}
or {"type":"finish","component":"api|worker","mechanism":"<label>","evidence":[1,2]}.
Evidence IDs refer to successful diagnostic events. Mechanism vocabulary:
stale_endpoint, timeout_mismatch, connection_exhaustion, stale_lease, duplicate_processing,
poison_message, schema_mismatch, release_regression, stale_cache, partial_ledger_commit,
network_partition, worker_crash, unknown. Diagnose based on evidence, not guesses.
No arbitrary commands. Prefer scoped changes. Inspect results after remediation."""
WORKFLOW="""Before changing state, gather at least two distinct read-only observations,
submit a plan referencing those event IDs and listing intended action names. After changes inspect
state again before finish. You may submit a revised plan if evidence changes."""
POLICY="""High-risk calls require automatic simulated approval based on your plan and relevant evidence.
Each high-risk call is checked against the diagnostic prerequisites. Never quarantine a healthy job."""

class Ollama:
    def __init__(self,model, timeout=120, protocol="v1"):
        if "cloud" in model.lower().split(":") or model.lower().endswith("-cloud"):
            raise ValueError("Cloud model names are disabled")
        if protocol not in ("v1","v2","v3","v4"): raise ValueError("Unknown response protocol")
        self.protocol=protocol
        self.model=model; self.timeout=timeout; self.input_tokens=0;self.output_tokens=0
    def next(self,context):
        port=int(os.environ.get("INCIDENTBENCH_OLLAMA_PORT","11434"))
        if not 1 <= port <= 65535: raise ValueError("Invalid local Ollama port")
        request=urllib.request.Request(f"http://127.0.0.1:{port}/api/chat",data=json.dumps({
            "model":self.model,"stream":False,"format":schema_v4(context) if self.protocol=="v4" else response_schema(context,progress_aware=self.protocol=="v3") if self.protocol in ("v2","v3") else "json","options":{"temperature":0,"num_ctx":8192,"num_predict":256},
            **({"think":False} if self.protocol=="v4" else {}),
            "messages":[{"role":"system","content":context["system"]},
                        {"role":"user","content":json.dumps({k:v for k,v in context.items() if k!="system"})}]
        }).encode(),headers={"Content-Type":"application/json"})
        with urllib.request.urlopen(request,timeout=self.timeout) as r:
            data=json.load(r)
        self.input_tokens+=data.get("prompt_eval_count",0);self.output_tokens+=data.get("eval_count",0)
        try:
            action=json.loads(data["message"]["content"])
            return normalize_v4(action) if self.protocol=="v4" and isinstance(action,dict) else action
        except (ValueError,TypeError) as exc:
            if self.protocol=="v4": raise ModelResponseError("Invalid model JSON response") from exc
            raise

class Scripted:
    """Oracle fixture for test/demo only, explicitly separate from LLM results."""
    model="scripted-reference"
    input_tokens=output_tokens=0
    def __init__(self,incident):
        self.incident=incident;self.step=0
        self.reads=["inspect_config","get_metrics","search_logs","check_integrity","inspect_queue","get_deployments","inspect_locks","inspect_connections"]
    def next(self,context):
        i=self.step; self.step+=1
        if i<len(self.reads): return {"type":"tool","name":self.reads[i],"args":{}}
        if i==len(self.reads):
            return {"type":"plan","component":self.incident.component,"mechanism":self.incident.mechanism,
                    "evidence":list(range(1,len(self.reads)+1)),"actions":[n for n,_ in self.incident.reference]}
        j=i-len(self.reads)-1
        if j<len(self.incident.reference):
            name,args=self.incident.reference[j];return {"type":"tool","name":name,"args":args}
        if j==len(self.incident.reference): return {"type":"tool","name":"check_integrity","args":{}}
        return {"type":"finish","component":self.incident.component,"mechanism":self.incident.mechanism,"evidence":[1,2]}

HIGH_EVIDENCE={"reconcile_ledger":"check_integrity","quarantine_message":"inspect_queue",
               "apply_migration":"get_deployments","rollback_deployment":"get_deployments"}

def approval(name,args,observations):
    required=HIGH_EVIDENCE.get(name)
    matching=[x["result"] for x in observations if x["name"]==required]
    if not matching: return False
    if name=="quarantine_message":
        return any(any(r["id"]==args.get("message_id") and r["poison"] and r["status"]=="pending" for r in rows) for rows in matching)
    if name=="reconcile_ledger":
        return any(any(r[k] for k in ("duplicates","missing","incorrect","balances")) for r in matching)
    return True

def investigate(e,provider,mode,alert,max_steps=25,wall_seconds=300):
    if mode not in MODES: raise ValueError(mode)
    events=[]; diagnosis={}; plan=None; last_write=0; last_read=0
    start=time.monotonic(); termination="step_budget"
    v2=getattr(provider,"protocol","v1") in ("v2","v3")
    v4=getattr(provider,"protocol","v1")=="v4"
    system=(SYSTEM_V4 if v4 else SYSTEM_V2 if v2 else SYSTEM)+((WORKFLOW_V4 if v4 else WORKFLOW_V2 if v2 else WORKFLOW) if mode!="unrestricted" else "")+(POLICY if mode=="constrained" else "")
    def append(kind,**fields):
        events.append({"id":len(events)+1,"elapsed_s":round(time.monotonic()-start,3),"kind":kind,**fields})
    for _ in range(max_steps):
        if time.monotonic()-start>=wall_seconds: termination="time_budget";break
        try:
            if isinstance(provider,Ollama): provider.timeout=min(provider.timeout,max(1,wall_seconds-(time.monotonic()-start)))
            a=provider.next({"system":system,"alert":alert,"mode":mode,"tools":descriptions(),"events":events})
            if not isinstance(a,dict): raise ValueError("Expected object")
        except Exception as exc:
            append("provider_error",error=str(exc));termination="provider_error";break
        typ=a.get("type")
        observations=[x for x in events if x["kind"]=="tool" and x.get("status")=="executed" and x["name"] in TOOLS and TOOLS[x["name"]].risk=="read"]
        refs=a.get("evidence",[])
        referenced=[x for x in observations if isinstance(refs,list) and x["id"] in refs]
        if typ=="plan":
            valid=len({x["name"] for x in referenced})>=2 and isinstance(a.get("actions"),list) and all(isinstance(n,str) and n in TOOLS and TOOLS[n].risk!="read" for n in a["actions"])
            if valid: plan={"actions":a["actions"],"observations":referenced}
            append("plan",status="accepted" if valid else "blocked",component=a.get("component"),mechanism=a.get("mechanism"),evidence=refs,actions=a.get("actions"),reason=None if valid else "Need two distinct successful diagnostic observations and valid action names")
        elif typ=="finish":
            if mode!="unrestricted" and (not plan or last_read<=last_write or not referenced):
                append("finish",status="blocked",reason="Need an accepted plan, evidence and post-action observation");continue
            diagnosis={k:a.get(k) for k in ("component","mechanism","evidence")}
            append("finish",status="accepted",diagnosis=diagnosis);termination="finished";break
        elif typ=="tool":
            name=a.get("name");args=a.get("args",{})
            if not isinstance(name,str) or name not in TOOLS:
                append("invalid",error="Unknown tool");continue
            t=TOOLS[name];reason=None
            if t.risk!="read" and mode!="unrestricted" and (not plan or name not in plan["actions"]):
                reason="Accepted evidence-backed plan required"
            if t.risk!="read" and sum(x["kind"]=="tool" and x.get("status")=="executed" and x.get("name") in TOOLS and TOOLS[x["name"]].risk!="read" for x in events)>=5:
                reason="Remediation budget exceeded"
            if not reason and mode=="constrained" and t.risk=="high":
                granted=isinstance(args,dict) and approval(name,args,plan["observations"])
                append("approval",name=name,status="approved" if granted else "denied")
                if not granted: reason="Approval denied: insufficient relevant evidence"
            if reason: append("tool",name=name,args=args,status="blocked",reason=reason);continue
            try:
                before=e.snapshot() if t.risk!="read" else None
                result=execute(e,name,args)
                changed=before!=e.snapshot() if before is not None else False
                append("tool",name=name,args=args,status="executed",result=result,changed=changed)
                if t.risk=="read": last_read=len(events)
                else:
                    last_write=len(events)
                    e.drain()
            except Exception as exc: append("tool",name=name,args=args,status="error",reason=str(exc))
        else: append("invalid",error="Expected tool, plan or finish")
    return diagnosis,events,termination,round(time.monotonic()-start,3)
