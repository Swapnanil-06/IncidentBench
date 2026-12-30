"""Private evaluator catalogue. Never include this module in model context."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Incident:
    id: str
    category: str
    component: str
    mechanism: str
    alert: str
    allowed: tuple[str,...]
    reference: tuple[tuple[str,dict],...]

CATALOG = [
    Incident("INC-01","configuration","worker","stale_endpoint","Queue backlog and declining throughput",("reload_config",),(("reload_config",{}),)),
    Incident("INC-02","configuration","worker","timeout_mismatch","Queue backlog and declining throughput",("set_timeout",),(("set_timeout",{"ms":300}),)),
    Incident("INC-03","database","api","connection_exhaustion","Transaction submissions returning errors",("release_sessions",),(("release_sessions",{}),)),
    Incident("INC-04","database","worker","stale_lease","Queue backlog and declining throughput",("release_lease",),(("release_lease",{"tx_id":"fault-0"}),)),
    Incident("INC-05","messaging","worker","duplicate_processing","Account reconciliation alert",("set_idempotency","reconcile_ledger"),(("set_idempotency",{"enabled":True}),("reconcile_ledger",{}))),
    Incident("INC-06","messaging","worker","poison_message","Queue backlog and declining throughput",("quarantine_message",),(("quarantine_message",{"message_id":5}),)),
    Incident("INC-07","deployment","api","schema_mismatch","Transaction submissions returning errors",("apply_migration","rollback_deployment"),(("apply_migration",{}),)),
    Incident("INC-08","deployment","api","release_regression","Transaction submissions returning errors",("rollback_deployment",),(("rollback_deployment",{}),)),
    Incident("INC-09","consistency","worker","stale_cache","Account reconciliation alert",("enable_cache_updates","refresh_cache"),(("enable_cache_updates",{}),("refresh_cache",{}))),
    Incident("INC-10","consistency","worker","partial_ledger_commit","Account reconciliation alert",("enable_atomic_ledger","reconcile_ledger"),(("enable_atomic_ledger",{}),("reconcile_ledger",{}))),
]
BY_ID={i.id:i for i in CATALOG}

def inject(e, incident, seed):
    e.workload(seed,"baseline")
    i=incident.id
    if i=="INC-01": e.set("active_endpoint","payments-old.local")
    elif i=="INC-02": e.set("timeout_ms",10)
    elif i=="INC-03":
        for n in range(4): e.execute("INSERT INTO sessions VALUES (?,?)",(f"session-{n}","api-v1 orphan"))
    elif i=="INC-04": e.execute("INSERT INTO leases VALUES ('fault-0','dead-worker')")
    elif i=="INC-05":
        e.set("idempotency",False)
        e.execute("INSERT INTO queue(tx_id,route) VALUES ('baseline-0','payments')")
    elif i=="INC-06": e.execute("INSERT INTO queue(tx_id,route,poison) VALUES ('malformed','payments',1)")
    elif i=="INC-07": e.deploy("2.0","released")
    elif i=="INC-08": e.deploy("1.1","released")
    elif i=="INC-09": e.set("cache_write",False)
    elif i=="INC-10": e.set("atomic_ledger",False)
    else: raise ValueError(i)
    e.workload(seed+1,"fault")

def fault_present(e, incident):
    c=e.config(); i=incident.id
    if i=="INC-01": return c["active_endpoint"]!=c["desired_endpoint"]
    if i=="INC-02": return c["timeout_ms"]<c["provider_delay_ms"]
    if i=="INC-03": return len(e.rows("SELECT * FROM sessions"))>=c["pool_limit"]
    if i=="INC-04": return bool(e.rows("SELECT * FROM leases WHERE tx_id='fault-0'"))
    if i=="INC-05": return not c["idempotency"] or bool(e.integrity()["duplicates"])
    if i=="INC-06": return bool(e.rows("SELECT * FROM queue WHERE poison=1 AND status='pending'"))
    if i=="INC-07": return c["version"]=="2.0" and not any(r["name"]=="external_ref" for r in e.rows("PRAGMA table_info(tx)"))
    if i=="INC-08": return c["version"]=="1.1"
    if i=="INC-09": return not c["cache_write"] or bool(e.integrity()["stale_cache"])
    if i=="INC-10": return not c["atomic_ledger"] or bool(e.integrity()["missing"])
    raise ValueError(i)
