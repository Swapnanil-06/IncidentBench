import json
import tempfile
import uuid
from pathlib import Path
from .agents import MODES, Ollama, Scripted, investigate
from .environment import Environment
from .incidents import CATALOG,inject,fault_present
from .evaluation import evaluate

def run(incident,mode,seed,model,output,steps=25,provider_metadata=None,protocol="v1"):
    with tempfile.TemporaryDirectory(prefix="incidentbench-") as tmp:
        e=Environment(Path(tmp)/"state.db");e.reset();inject(e,incident,seed)
        if not fault_present(e,incident): raise RuntimeError("Fault did not manifest")
        before=e.snapshot()
        provider=Scripted(incident) if model=="scripted-reference" else Ollama(model,protocol=protocol)
        diagnosis,events,termination,duration=investigate(e,provider,mode,incident.alert,max_steps=steps)
        after=e.snapshot()
        metrics=evaluate(e,incident,diagnosis,events,seed)
        run={"id":uuid.uuid4().hex[:12],"incident":incident.id,"category":incident.category,"alert":incident.alert,
             "mode":mode,"seed":seed,"model":model,"source":"scripted_reference" if model=="scripted-reference" else "local_llm",
             "protocol":protocol,"provider_metadata":provider_metadata or {},"max_steps":steps,"wall_seconds":300,
             "termination":termination,"duration_s":duration,"input_tokens":provider.input_tokens,"output_tokens":provider.output_tokens,
             "diagnosis":diagnosis,"events":events,"metrics":metrics,"before":before,"after":after,"verified":e.snapshot()}
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    (output/(run["id"]+".json")).write_text(json.dumps(run,indent=2),encoding="utf-8")
    return run

def suite(name):
    if name=="development":return CATALOG[:6]
    if name=="validation":return CATALOG[6:8]
    if name=="heldout":return CATALOG[8:]
    if name=="all":return CATALOG
    raise ValueError(name)
