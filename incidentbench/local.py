"""Launch an isolated, local-only Ollama instance and run a reproducible pilot."""
import argparse
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import time
import urllib.request

from .agents import MODES
from .incidents import BY_ID
from .runner import run, suite

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model",default="llama3.2")
    parser.add_argument("--model-dir",type=Path,default=Path.home()/".ollama"/"models")
    parser.add_argument("--incidents",nargs="+",choices=BY_ID)
    parser.add_argument("--agents",nargs="+",choices=MODES,default=list(MODES))
    parser.add_argument("--suite",choices=["development","validation","heldout","all"],default="development")
    parser.add_argument("--seed",type=int,default=42)
    parser.add_argument("--repeats",type=int,default=1)
    parser.add_argument("--steps",type=int,default=25)
    parser.add_argument("--protocol",choices=["v1","v2","v3","v4"],default="v1")
    parser.add_argument("--output",type=Path,default=Path(".runs/llm"))
    parser.add_argument("--continue-on-provider-error",action="store_true")
    parser.add_argument("--execution-site",default="local-machine",choices=["local-machine","github-actions-cpu"])
    args=parser.parse_args()
    if args.repeats<1 or args.steps<1:
        parser.error("positive repeats and steps required")
    if shutil.which("ollama") is None:
        parser.error("Ollama executable was not found")
    if not args.model_dir.is_dir():
        parser.error("local model directory does not exist")

    args.output.mkdir(parents=True,exist_ok=True)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        port=sock.getsockname()[1]
    env=dict(os.environ,OLLAMA_HOST=f"127.0.0.1:{port}",
             OLLAMA_MODELS=str(args.model_dir.resolve()),OLLAMA_NO_CLOUD="1",
             OLLAMA_NOPRUNE="1",OLLAMA_NUM_PARALLEL="1",OLLAMA_CONTEXT_LENGTH="8192")
    log_path=args.output/"ollama.log"
    with log_path.open("a",encoding="utf-8") as log:
        flags=subprocess.CREATE_NO_WINDOW if os.name=="nt" else 0
        proc=subprocess.Popen(["ollama","serve"],env=env,stdout=log,stderr=subprocess.STDOUT,
                              creationflags=flags)
        previous_port=os.environ.get("INCIDENTBENCH_OLLAMA_PORT")
        os.environ["INCIDENTBENCH_OLLAMA_PORT"]=str(port)
        try:
            url=f"http://127.0.0.1:{port}"
            deadline=time.monotonic()+90
            while time.monotonic()<deadline:
                if proc.poll() is not None:
                    raise RuntimeError(f"Ollama exited; see {log_path}")
                try:
                    with urllib.request.urlopen(url+"/api/tags",timeout=2) as r:
                        tags=json.load(r)["models"]
                    break
                except (OSError,ValueError):
                    time.sleep(1)
            else:
                raise RuntimeError(f"Ollama did not become ready; see {log_path}")
            name=args.model if ":" in args.model else args.model+":latest"
            model=next((tag for tag in tags if tag["name"]==name),None)
            if not model:
                raise RuntimeError(f"Model {name!r} not found locally; download it before running")
            with urllib.request.urlopen(url+"/api/version",timeout=5) as r:
                version=json.load(r).get("version")
            print(f"Local model ready: {name} ({model['details'].get('quantization_level')}); Ollama {version}",flush=True)
            scenarios=[BY_ID[k] for k in args.incidents] if args.incidents else suite(args.suite)
            completed=0
            for rep in range(args.repeats):
                for incident in scenarios:
                    for mode in args.agents:
                        result=run(incident,mode,args.seed+rep,args.model,args.output,args.steps,
                                   provider_metadata={"model_digest":model["digest"],"model_details":model["details"],
                                                      "ollama_version":version,"cloud_disabled":True,"execution_site":args.execution_site},protocol=args.protocol)
                        print(result["id"],incident.id,mode,result["metrics"]["verdict"],
                              result["termination"],f"{result['duration_s']:.1f}s",flush=True)
                        if result["termination"]=="provider_error" and not args.continue_on_provider_error:
                            raise RuntimeError("Provider failure; see trace and server log")
                        completed+=1
            print(f"Completed {completed} local model investigations",flush=True)
        finally:
            if previous_port is None: os.environ.pop("INCIDENTBENCH_OLLAMA_PORT",None)
            else: os.environ["INCIDENTBENCH_OLLAMA_PORT"]=previous_port
            proc.terminate()
            try: proc.wait(timeout=10)
            except subprocess.TimeoutExpired: proc.kill(); proc.wait()

if __name__=="__main__": main()
