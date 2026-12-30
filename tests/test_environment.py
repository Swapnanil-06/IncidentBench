import tempfile
import unittest
from pathlib import Path
from incidentbench.environment import Environment

class EnvironmentTest(unittest.TestCase):
    def test_baseline_and_duplicate_submission(self):
        with tempfile.TemporaryDirectory() as tmp:
            e=Environment(Path(tmp)/"state.db"); e.reset()
            self.assertEqual(e.workload(42,"baseline"),4)
            self.assertTrue(e.submit("baseline-0",1,100))
            e.drain()
            self.assertEqual(e.metrics()["completed"],4)
            self.assertFalse(any(e.integrity().values()))
