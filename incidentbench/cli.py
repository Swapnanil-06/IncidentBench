import argparse
import json
from pathlib import Path
from .agents import MODES
from .incidents import CATALOG,BY_ID
from .runner import run,suite

def main():
    p=argparse.ArgumentParser(prog="incidentbench")
    sub=p.add_subparsers(dest="cmd",required=True)
    sub.add_parser("list")
    for command in ("run","compare"):
        s=sub.add_parser(command)
        if command=="run":
            s.add_argument("--incident",choices=BY_ID,required=True)
            s.add_argument("--agent",choices=MODES,default="structured")
        else:
            s.add_argument("--suite",choices=["development","validation","heldout","all"],default="development")
            s.add_argument("--repeats",type=int,default=1)
        s.add_argument("--model",default="scripted-reference")
        s.add_argument("--protocol",choices=["v1","v2","v3","v4"],default="v1")
        s.add_argument("--seed",type=int,default=42)
        s.add_argument("--steps",type=int,default=25)
        s.add_argument("--output",default=".runs")
    s=sub.add_parser("export");s.add_argument("--input",default=".runs");s.add_argument("--output",default="web/results.json")
    s=sub.add_parser("replay");s.add_argument("id");s.add_argument("--input",default=".runs")
    a=p.parse_args()
    if a.cmd=="list":
        for i in CATALOG: print(i.id,i.category,i.alert)
    elif a.cmd=="export":
        runs=[json.loads(f.read_text(encoding="utf-8")) for f in sorted(Path(a.input).glob("*.json"))]
        dest=Path(a.output);dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_text(json.dumps(runs),encoding="utf-8");print(f"Exported {len(runs)} runs to {dest}")
    elif a.cmd=="replay":
        print((Path(a.input)/(a.id+".json")).read_text(encoding="utf-8"))
    else:
        scenarios=[BY_ID[a.incident]] if a.cmd=="run" else suite(a.suite)
        modes=[a.agent] if a.cmd=="run" else MODES
        for r in range(getattr(a,"repeats",1)):
            for incident in scenarios:
                for mode in modes:
                    result=run(incident,mode,a.seed+r,a.model,a.output,a.steps,protocol=a.protocol)
                    print(result["id"],incident.id,mode,result["metrics"]["verdict"],result["termination"],flush=True)
                    if result["termination"]=="provider_error": raise SystemExit("Local provider unavailable or returned an invalid response; failed trace retained.")

if __name__=="__main__": main()
