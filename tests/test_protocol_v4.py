import unittest
from incidentbench.protocol_v4 import schema,normalize

def variants(s): return s.get("oneOf",[s])

def read(i,n): return {"id":i,"kind":"tool","status":"executed","name":n}

class TypedProtocolTest(unittest.TestCase):
    def test_read_only_before_plan(self):
        rows=variants(schema({"mode":"constrained","events":[]}))
        self.assertTrue(all(r["properties"]["type"]["const"]=="tool" for r in rows))
        self.assertNotIn("reload_config",[r["properties"]["name"]["const"] for r in rows])
    def test_plan_and_evidence(self):
        events=[read(i,n) for i,n in enumerate(("get_metrics","search_logs","inspect_config"),1)]
        rows=variants(schema({"mode":"structured","events":events}))
        plan=next(x for x in rows if x["properties"]["type"]["const"]=="plan")
        self.assertEqual(plan["properties"]["evidence1"]["enum"],[1,2,3])
        events.append({"id":4,"kind":"plan","status":"accepted","actions":["reload_config"]})
        rows=variants(schema({"mode":"structured","events":events}))
        self.assertEqual(rows[0]["properties"]["name"]["const"],"reload_config")
        self.assertNotIn("plan",[x["properties"]["type"]["const"] for x in rows])
    def test_normalization(self):
        self.assertEqual(normalize({"type":"plan","evidence1":1,"evidence2":2,"action1":"reload_config","action2":"none"}),{"type":"plan","evidence":[1,2],"actions":["reload_config"]})
