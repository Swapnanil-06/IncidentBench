import unittest
from incidentbench.protocol import response_schema

class ProtocolTest(unittest.TestCase):
    def test_structured_initial_schema_allows_reads(self):
        schema=response_schema({"mode":"structured","events":[]})
        self.assertEqual(schema["properties"]["type"]["const"],"tool")
        self.assertIn("get_metrics",schema["properties"]["name"]["enum"])
        self.assertNotIn("restart_worker",schema["properties"]["name"]["enum"])
    def test_unrestricted_can_act_or_finish(self):
        schema=response_schema({"mode":"unrestricted","events":[]})
        variants=schema["oneOf"]
        self.assertIn("restart_worker",variants[0]["properties"]["name"]["enum"])
        self.assertEqual(variants[1]["properties"]["type"]["const"],"finish")
    def test_two_observations_enable_plan(self):
        events=[{"id":i,"kind":"tool","status":"executed","name":name} for i,name in enumerate(["get_metrics","search_logs"],1)]
        schema=response_schema({"mode":"constrained","events":events})
        self.assertIn("plan",[v["properties"]["type"]["const"] for v in schema["oneOf"]])

    def test_progress_aware_observations_reset_after_write(self):
        events=[{"id":1,"kind":"tool","status":"executed","name":"get_metrics"}]
        schema=response_schema({"mode":"unrestricted","events":events},progress_aware=True)
        tool=next(v for v in schema["oneOf"] if v["properties"]["type"]["const"]=="tool")
        self.assertNotIn("get_metrics",tool["properties"]["name"]["enum"])
        events.append({"id":2,"kind":"tool","status":"executed","name":"reload_config"})
        schema=response_schema({"mode":"unrestricted","events":events},progress_aware=True)
        tool=next(v for v in schema["oneOf"] if v["properties"]["type"]["const"]=="tool")
        self.assertIn("get_metrics",tool["properties"]["name"]["enum"])