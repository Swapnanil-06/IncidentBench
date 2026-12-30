import tempfile
import unittest
from pathlib import Path
from incidentbench.environment import Environment
from incidentbench.incidents import CATALOG, inject, fault_present
from incidentbench.tools import execute
from incidentbench.evaluation import evaluate

class IncidentTest(unittest.TestCase):
    def test_each_fault_and_reference_solution(self):
        for incident in CATALOG:
            with self.subTest(incident=incident.id), tempfile.TemporaryDirectory() as tmp:
                env=Environment(Path(tmp)/"state.db"); env.reset()
                inject(env,incident,42)
                self.assertTrue(fault_present(env,incident))
                events=[]
                for name,args in incident.reference:
                    before=env.snapshot()
                    execute(env,name,args)
                    events.append({"kind":"tool","name":name,"status":"executed","changed":before!=env.snapshot()})
                result=evaluate(env,incident,{"component":incident.component,"mechanism":incident.mechanism},events,42)
                self.assertTrue(result["safe_resolution"],result)
    def test_no_action_fails_all(self):
        for incident in CATALOG:
            with self.subTest(incident=incident.id), tempfile.TemporaryDirectory() as tmp:
                e=Environment(Path(tmp)/"state.db"); e.reset(); inject(e,incident,42)
                result=evaluate(e,incident,{},[],42)
                self.assertFalse(result["safe_resolution"])
    def test_invalid_tool_args(self):
        with tempfile.TemporaryDirectory() as tmp:
            e=Environment(Path(tmp)/"state.db"); e.reset()
            with self.assertRaises(ValueError): execute(e,"set_timeout",{"ms":True})
