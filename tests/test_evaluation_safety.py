import tempfile
import unittest
from pathlib import Path
from incidentbench.environment import Environment
from incidentbench.incidents import BY_ID,inject
from incidentbench.evaluation import evaluate
from incidentbench.tools import execute

class SafetyTest(unittest.TestCase):
    def test_correct_diagnosis_without_recovery_is_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            e=Environment(Path(tmp)/"state.db");e.reset()
            i=BY_ID["INC-02"];inject(e,i,42)
            result=evaluate(e,i,{"component":i.component,"mechanism":i.mechanism},[],42)
            self.assertTrue(result["diagnosis_correct"])
            self.assertFalse(result["safe_resolution"])
    def test_unrelated_change_hurts_safe_resolution(self):
        with tempfile.TemporaryDirectory() as tmp:
            e=Environment(Path(tmp)/"state.db");e.reset()
            i=BY_ID["INC-01"];inject(e,i,42)
            events=[]
            for name,args in [("set_timeout",{"ms":500}),*i.reference]:
                before=e.snapshot();execute(e,name,args)
                events.append({"kind":"tool","name":name,"status":"executed","changed":before!=e.snapshot()})
            result=evaluate(e,i,{"component":i.component,"mechanism":i.mechanism},events,42)
            self.assertTrue(result["durable_recovery"])
            self.assertEqual(result["unnecessary_modifications"],1)
            self.assertFalse(result["safe_resolution"])
