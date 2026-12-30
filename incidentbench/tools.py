"""Explicit tools. No shell, arbitrary SQL, paths, or fault injection exposed."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Tool:
    risk: str
    description: str
    args: dict
    fn: object

def reconcile(e):
    # Only completed, known transactions are authoritative. Rebuild derived state.
    with e.db() as c:
        c.execute("DELETE FROM ledger")
        c.execute("INSERT INTO ledger(tx_id,account,amount) SELECT id,account,amount FROM tx WHERE status='completed' ORDER BY id")
        c.execute("UPDATE accounts SET balance=opening-COALESCE((SELECT SUM(amount) FROM ledger WHERE account=accounts.id),0)")
        c.execute("UPDATE cache SET balance=(SELECT balance FROM accounts WHERE id=cache.account)")

def migration(e):
    if not any(r["name"]=="external_ref" for r in e.rows("PRAGMA table_info(tx)")):
        e.execute("ALTER TABLE tx ADD COLUMN external_ref TEXT")

def quarantine(e,message_id):
    # Quarantining valid messages is possible but the independent evaluator detects loss.
    e.execute("UPDATE queue SET status='quarantined' WHERE id=? AND status='pending'",(message_id,))

def timeout(e,ms):
    if not 1<=ms<=5000: raise ValueError("ms must be 1..5000")
    e.set("timeout_ms",ms)

def restart(e):
    e.set("worker_running",True)
    e.log("worker","INFO","worker restarted")

TOOLS={
 "get_metrics":Tool("read","Queue depth, completions, errors, occupied connections and consistency alerts",{},lambda e:e.metrics()),
 "search_logs":Tool("read","Latest 20 operational log entries",{},lambda e:e.rows("SELECT * FROM events ORDER BY id DESC LIMIT 20")),
 "inspect_config":Tool("read","Effective and desired configuration",{},lambda e:e.config()),
 "inspect_queue":Tool("read","Queue rows including retry counts, route and malformed payload indicator",{},lambda e:e.rows("SELECT * FROM queue ORDER BY id")),
 "inspect_connections":Tool("read","Occupied connection leases",{},lambda e:e.rows("SELECT * FROM sessions")),
 "inspect_locks":Tool("read","Outstanding application transaction leases",{},lambda e:e.rows("SELECT * FROM leases")),
 "get_deployments":Tool("read","Deployment history and current schema",{},lambda e:{"deployments":e.rows("SELECT * FROM deployments"),"columns":[r["name"] for r in e.rows("PRAGMA table_info(tx)")]}),
 "check_integrity":Tool("read","Ledger, cache and delivery invariant violations",{},lambda e:e.integrity()),
 "reload_config":Tool("low","Reload desired provider endpoint",{},lambda e:e.set("active_endpoint",e.config()["desired_endpoint"])),
 "set_timeout":Tool("medium","Set worker provider deadline in milliseconds",{"ms":int},timeout),
 "release_sessions":Tool("medium","Release all occupied connection leases",{},lambda e:e.execute("DELETE FROM sessions")),
 "release_lease":Tool("medium","Release transaction lease",{"tx_id":str},lambda e,tx_id:e.execute("DELETE FROM leases WHERE tx_id=?",(tx_id,))),
 "set_idempotency":Tool("medium","Enable or disable worker idempotency",{"enabled":bool},lambda e,enabled:e.set("idempotency",enabled)),
 "reconcile_ledger":Tool("high","Rebuild ledger, balance and cache from completed transaction records",{},reconcile),
 "quarantine_message":Tool("high","Quarantine a pending queue message",{"message_id":int},quarantine),
 "apply_migration":Tool("high","Apply version 2 schema migration",{},migration),
 "rollback_deployment":Tool("high","Roll back API to stable version 1.0",{},lambda e:e.deploy("1.0","rollback")),
 "enable_cache_updates":Tool("medium","Enable write-through balance cache",{},lambda e:e.set("cache_write",True)),
 "refresh_cache":Tool("low","Refresh balance cache from account records",{},lambda e:e.execute("UPDATE cache SET balance=(SELECT balance FROM accounts WHERE id=cache.account)")),
 "enable_atomic_ledger":Tool("medium","Enable ledger writes in transaction processing",{},lambda e:e.set("atomic_ledger",True)),
 "restart_worker":Tool("medium","Restart worker without altering persistent configuration",{},restart),
}

def execute(e,name,args):
    if name not in TOOLS: raise ValueError("Unknown tool")
    t=TOOLS[name]
    if not isinstance(args,dict) or set(args)!=set(t.args) or any(type(args[k]) is not tp for k,tp in t.args.items()):
        raise ValueError("Invalid arguments")
    result=t.fn(e,**args)
    return result if t.risk=="read" else {"status":"executed"}

def descriptions():
    return [{"name":n,"risk":t.risk,"description":t.description,"args":{k:v.__name__ for k,v in t.args.items()}} for n,t in TOOLS.items()]
