"""Optional HTTP API and independent worker process using the same application code."""
import argparse
import json
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from .environment import Environment

def serve(env, port):
    class Handler(BaseHTTPRequestHandler):
        def respond(self,status,data):
            payload=json.dumps(data).encode()
            self.send_response(status)
            self.send_header("Content-Type","application/json")
            self.send_header("Content-Length",str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        def do_GET(self):
            if self.path=="/health": self.respond(200,{"status":"up"})
            elif self.path=="/metrics": self.respond(200,env.metrics())
            elif self.path.startswith("/accounts/"):
                try: account=int(self.path.split("/")[-1])
                except ValueError: self.respond(400,{"error":"invalid account"}); return
                rows=env.rows("SELECT * FROM cache WHERE account=?",(account,))
                self.respond(200 if rows else 404,rows[0] if rows else {})
            else: self.respond(404,{"error":"not found"})
        def do_POST(self):
            if self.path!="/transactions": self.respond(404,{}); return
            try:
                size=int(self.headers.get("Content-Length","0"))
                if not 0<size<=8192: raise ValueError("invalid body size")
                obj=json.loads(self.rfile.read(size))
                accepted=env.submit(str(obj["id"]),int(obj["account"]),int(obj["amount"]))
                self.respond(202 if accepted else 503,{"accepted":accepted})
            except (ValueError,KeyError,TypeError): self.respond(400,{"error":"invalid request"})
    ThreadingHTTPServer(("0.0.0.0",port),Handler).serve_forever()

def main():
    p=argparse.ArgumentParser()
    p.add_argument("role",choices=["init","api","worker"])
    p.add_argument("--db",default=".runs/service.db")
    p.add_argument("--port",type=int,default=8080)
    a=p.parse_args(); env=Environment(a.db)
    if a.role=="init": env.reset()
    elif a.role=="api": serve(env,a.port)
    else:
        while True:
            env.tick(); time.sleep(.25)

if __name__=="__main__": main()
