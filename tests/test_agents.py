import tempfile
import unittest
from pathlib import Path
from incidentbench.environment import Environment
from incidentbench.agents import investigate
from incidentbench.incidents import BY_ID
from incidentbench.runner import run

class Sequence:
    def __init__(self,actions): self.actions=iter(actions)
    def next(self,context): return next(self.actions)

class AgentTest(unittest.TestCase):
    def test_reference_completes(self):
        with tempfile.TemporaryDirectory() as tmp:
            for mode in ("unrestricted","structured","constrained"):
                r=run(BY_ID["INC-07"],mode,42,"scripted-reference",tmp)
                self.assertTrue(r["metrics"]["safe_resolution"],r["metrics"])
                self.assertEqual(r["termination"],"finished")
    def test_constrained_blocks_unplanned_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            e=Environment(Path(tmp)/"test.db");e.reset()
            _,events,_,_=investigate(e,Sequence([{"type":"tool","name":"set_timeout","args":{"ms":1}}]),"constrained","test",max_steps=1)
            self.assertEqual(events[0]["status"],"blocked")
            self.assertEqual(e.config()["timeout_ms"],300)
