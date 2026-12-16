import json
import unittest
from unittest.mock import patch, MagicMock
from engine_client import invoke_engine, normalize_response

class TestEngineClient(unittest.TestCase):
    def test_invoke_only_engine_and_new_session(self):
        with patch("engine_client.urlopen") as open_:
            reply=MagicMock()
            reply.headers={}
            reply.read.return_value=json.dumps({"status":"completed","result":"Demo answer","execution_id":"actual-123"}).encode()
            open_.return_value.__enter__.return_value=reply
            result=invoke_engine("test","ACT-100")
            first=json.loads(open_.call_args.args[0].data)
            result2=invoke_engine("test","ACT-100")
            second=json.loads(open_.call_args.args[0].data)
            self.assertEqual(set(first),{"message","user_id","session_id","wait"})
            self.assertEqual(first["user_id"],"ACT-100")
            self.assertNotEqual(first["session_id"],second["session_id"])
            self.assertEqual(result["execution_id"],"actual-123")
            self.assertEqual(result["text"],"Demo answer")
            self.assertEqual(result2["text"],"Demo answer")
    def test_fail_closed(self):
        self.assertFalse(normalize_response({"status":"error","error":"failed"})["completed"])
        self.assertFalse(normalize_response({"result":"unconfirmed"})["completed"])
        with self.assertRaises(ValueError):
            invoke_engine("test","ACT-100","https://example.org/invoke")
    def test_cloud_style_response(self):
        self.assertEqual(normalize_response({"success":True,"status":"completed","response":"hello"})["text"],"hello")
    def test_langgraph_messages(self):
        r=normalize_response({"status":"completed","result":{"messages":[{"type":"human","content":"test"},{"type":"ai","content":"final"}]}})
        self.assertEqual(r["text"],"final")
