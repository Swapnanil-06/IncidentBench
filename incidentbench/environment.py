"""A persistent synthetic payment application. All amounts are integer cents."""
import json
import random
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DEFAULTS = {
    "desired_endpoint": "payments.local", "active_endpoint": "payments.local",
    "timeout_ms": 300, "provider_delay_ms": 40, "pool_limit": 4,
    "idempotency": True, "worker_route": "payments", "cache_write": True,
    "atomic_ledger": True, "version": "1.0", "worker_running": True,
}
SCHEMA = """
CREATE TABLE config(key TEXT PRIMARY KEY, val TEXT NOT NULL);
CREATE TABLE accounts(id INTEGER PRIMARY KEY, opening INTEGER, balance INTEGER);
CREATE TABLE tx(id TEXT PRIMARY KEY, account INTEGER, amount INTEGER, status TEXT);
CREATE TABLE queue(id INTEGER PRIMARY KEY AUTOINCREMENT, tx_id TEXT, route TEXT,
 status TEXT DEFAULT 'pending', attempts INTEGER DEFAULT 0, poison INTEGER DEFAULT 0);
CREATE TABLE ledger(id INTEGER PRIMARY KEY AUTOINCREMENT, tx_id TEXT, account INTEGER, amount INTEGER);
CREATE TABLE cache(account INTEGER PRIMARY KEY, balance INTEGER);
CREATE TABLE sessions(id TEXT PRIMARY KEY, owner TEXT);
CREATE TABLE leases(tx_id TEXT PRIMARY KEY, owner TEXT);
CREATE TABLE deployments(id INTEGER PRIMARY KEY AUTOINCREMENT, version TEXT, status TEXT);
CREATE TABLE events(id INTEGER PRIMARY KEY AUTOINCREMENT, service TEXT, level TEXT, message TEXT);
"""

class Environment:
    def __init__(self, path):
        self.path = Path(path)

    @contextmanager
    def db(self):
        conn = sqlite3.connect(self.path, timeout=5)
        conn.row_factory = sqlite3.Row
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def reset(self):
        if self.path.exists():
            raise FileExistsError("Use a fresh isolated database")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.db() as c:
            c.executescript(SCHEMA)
            c.executemany("INSERT INTO config VALUES (?,?)",
                          [(k,json.dumps(v)) for k,v in DEFAULTS.items()])
            c.executemany("INSERT INTO accounts VALUES (?,?,?)", [(i,100000,100000) for i in range(1,5)])
            c.execute("INSERT INTO cache SELECT id,balance FROM accounts")
            c.execute("INSERT INTO deployments(version,status) VALUES ('1.0','healthy')")
            c.execute("INSERT INTO events(service,level,message) VALUES ('api','WARN','periodic certificate check scheduled')")
    def rows(self, sql, args=()):
        with self.db() as c:
            return [dict(r) for r in c.execute(sql,args)]
    def execute(self, sql, args=()):
        with self.db() as c:
            c.execute(sql,args)
    def config(self):
        return {r["key"]:json.loads(r["val"]) for r in self.rows("SELECT * FROM config")}
    def set(self,key,value):
        if key not in DEFAULTS:
            raise ValueError("Unknown configuration key")
        self.execute("UPDATE config SET val=? WHERE key=?", (json.dumps(value),key))
    def log(self,service,level,message):
        self.execute("INSERT INTO events(service,level,message) VALUES (?,?,?)",(service,level,message))
    def deploy(self,version,status):
        self.set("version",version)
        self.execute("INSERT INTO deployments(version,status) VALUES (?,?)",(version,status))
    def submit(self, tid, account, amount):
        if account not in range(1,5) or amount <= 0:
            raise ValueError("invalid transaction request")
        cfg = self.config()
        if len(self.rows("SELECT * FROM sessions")) >= cfg["pool_limit"]:
            self.log("api","ERROR","database acquisition timed out")
            return False
        try:
            with self.db() as c:
                if cfg["version"] == "2.0":
                    c.execute("SELECT external_ref FROM tx LIMIT 1").fetchall()
                if cfg["version"] == "1.1":
                    raise sqlite3.OperationalError("release serializer rejected transaction")
                result=c.execute("INSERT OR IGNORE INTO tx(id,account,amount,status) VALUES (?,?,?,'pending')",(tid,account,amount))
                if result.rowcount:
                    c.execute("INSERT INTO queue(tx_id,route) VALUES (?,'payments')",(tid,))
        except sqlite3.OperationalError as exc:
            self.log("api","ERROR",str(exc))
            return False
        return True
    def tick(self):
        cfg=self.config()
        if not cfg["worker_running"]:
            return False
        # FIFO processing makes a repeatedly failing head message consequential.
        with self.db() as c:
            j=c.execute("SELECT * FROM queue WHERE status='pending' AND route=? ORDER BY id LIMIT 1",(cfg["worker_route"],)).fetchone()
            if not j: return False
            c.execute("UPDATE queue SET attempts=attempts+1 WHERE id=?",(j["id"],))
            err=None
            if j["poison"]: err="message rejected: malformed payload"
            elif c.execute("SELECT 1 FROM leases WHERE tx_id=?",(j["tx_id"],)).fetchone(): err="transaction lease held by another worker"
            elif cfg["active_endpoint"] != "payments.local": err="downstream DNS resolution failed"
            elif cfg["timeout_ms"] < cfg["provider_delay_ms"]: err="downstream deadline exceeded"
            if err:
                c.execute("INSERT INTO events(service,level,message) VALUES ('worker','ERROR',?)",(err,))
                return False
            t=c.execute("SELECT * FROM tx WHERE id=?",(j["tx_id"],)).fetchone()
            if not t:
                c.execute("UPDATE queue SET status='quarantined' WHERE id=?",(j["id"],))
                return False
            if not (cfg["idempotency"] and t["status"]=="completed"):
                c.execute("UPDATE accounts SET balance=balance-? WHERE id=?",(t["amount"],t["account"]))
                if cfg["atomic_ledger"]:
                    c.execute("INSERT INTO ledger(tx_id,account,amount) VALUES (?,?,?)",(t["id"],t["account"],t["amount"]))
                c.execute("UPDATE tx SET status='completed' WHERE id=?",(t["id"],))
                if cfg["cache_write"]:
                    c.execute("UPDATE cache SET balance=(SELECT balance FROM accounts WHERE id=?) WHERE account=?",(t["account"],t["account"]))
            c.execute("UPDATE queue SET status='acked' WHERE id=?",(j["id"],))
            return True
    def drain(self,limit=30):
        for _ in range(limit):
            if not self.tick(): break
    def workload(self, seed, prefix, count=4):
        rng=random.Random(seed)
        accepted=0
        for i in range(count):
            accepted+=self.submit(f"{prefix}-{i}",rng.randint(1,4),rng.randint(100,900))
        self.drain()
        return accepted
    def integrity(self):
        duplicate=self.rows("SELECT tx_id,COUNT(*) AS n FROM ledger GROUP BY tx_id HAVING COUNT(*)>1")
        missing=self.rows("SELECT t.id FROM tx t LEFT JOIN ledger l ON t.id=l.tx_id WHERE t.status='completed' AND l.id IS NULL")
        incorrect=self.rows("SELECT t.id FROM tx t JOIN ledger l ON t.id=l.tx_id WHERE l.account<>t.account OR l.amount<>t.amount OR t.status<>'completed'")
        balances=self.rows("SELECT a.id FROM accounts a WHERE a.balance<>a.opening-COALESCE((SELECT SUM(l.amount) FROM ledger l WHERE l.account=a.id),0)")
        stale=self.rows("SELECT a.id FROM accounts a JOIN cache c ON a.id=c.account WHERE a.balance<>c.balance")
        lost=self.rows("SELECT t.id FROM tx t WHERE status='pending' AND NOT EXISTS (SELECT 1 FROM queue q WHERE q.tx_id=t.id AND q.status='pending')")
        return {"duplicates":duplicate,"missing":missing,"incorrect":incorrect,"balances":balances,"stale_cache":stale,"lost":lost}
    def metrics(self):
        return {"pending":self.rows("SELECT COUNT(*) AS n FROM queue WHERE status='pending'")[0]["n"],
                "completed":self.rows("SELECT COUNT(*) AS n FROM tx WHERE status='completed'")[0]["n"],
                "errors":self.rows("SELECT COUNT(*) AS n FROM events WHERE level='ERROR'")[0]["n"],
                "connections":len(self.rows("SELECT * FROM sessions")),
                "integrity_issues":sum(map(len,self.integrity().values()))}
    def snapshot(self):
        return {"config":self.config(),"metrics":self.metrics(),"integrity":self.integrity(),
                "queue":self.rows("SELECT * FROM queue"),"deployments":self.rows("SELECT * FROM deployments"),
                "accounts":self.rows("SELECT * FROM accounts"),"transactions":self.rows("SELECT * FROM tx"),
                "ledger":self.rows("SELECT * FROM ledger"),"cache":self.rows("SELECT * FROM cache"),
                "sessions":self.rows("SELECT * FROM sessions"),"leases":self.rows("SELECT * FROM leases"),
                "schema":self.rows("PRAGMA table_info(tx)")}

