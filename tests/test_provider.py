import json
import unittest
from unittest.mock import patch
from incidentbench.agents import Ollama

class Response:
    def __enter__(self): return self
    def __exit__(self,*a): pass
    def read(self): return json.dumps({"message":{"content":"{\"type\":\"tool\",\"name\":\"get_metrics\",\"args\":{}}"},"prompt_eval_count":123,"eval_count":17}).encode()

class ProviderTest(unittest.TestCase):
    @patch("incidentbench.agents.urllib.request.urlopen",return_value=Response())
    def test_local_request_and_usage(self,open_url):
        model=Ollama("llama3.2")
        action=model.next({"system":"test","alert":"test"})
        self.assertEqual(action["name"],"get_metrics")
        self.assertEqual(model.input_tokens,123)
        self.assertEqual(model.output_tokens,17)
        request=open_url.call_args.args[0]
        self.assertEqual(request.full_url,"http://127.0.0.1:11434/api/chat")
        self.assertFalse(json.loads(request.data)["stream"])
    def test_reject_cloud_names(self):
        with self.assertRaises(ValueError): Ollama("some-model:cloud")
