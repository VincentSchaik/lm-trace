"""Tests of the A2A agent (a2a_lab.py): the JSON-RPC methods, the task states and the errors. No network."""
import json, os, sys, time, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import a2a_lab

a2a_lab.ECHO_DELAY = 0.05


def call(method, params, version="1.0"):
    return a2a_lab.rpc(json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}), version)


def message(text="Hi", **kw):
    return {"message": {"messageId": "m1", "role": "ROLE_USER", "parts": [{"text": text}]}, **kw}


class A2ATest(unittest.TestCase):
    def test_card(self):
        c = a2a_lab.card()
        for k in ("name", "description", "supportedInterfaces", "version", "capabilities", "defaultInputModes", "defaultOutputModes", "skills"):
            self.assertIn(k, c)
        self.assertEqual(c["supportedInterfaces"][0]["protocolBinding"], "JSONRPC")
        self.assertEqual(c["supportedInterfaces"][0]["protocolVersion"], "1.0")

    def test_send_waits_by_default(self):
        task = call("SendMessage", message("Hello"))["result"]["task"]
        self.assertEqual(task["status"]["state"], "TASK_STATE_COMPLETED")
        self.assertEqual(task["artifacts"][0]["parts"][0]["text"], "Echo: Hello")

    def test_return_immediately_then_poll(self):
        task = call("SendMessage", message(configuration={"returnImmediately": True}))["result"]["task"]
        self.assertEqual(task["status"]["state"], "TASK_STATE_SUBMITTED")
        for _ in range(50):
            t = call("GetTask", {"id": task["id"]})["result"]
            if t["status"]["state"] == "TASK_STATE_COMPLETED":
                break
            time.sleep(0.02)
        self.assertEqual(t["status"]["state"], "TASK_STATE_COMPLETED")
        self.assertNotIn("history", call("GetTask", {"id": task["id"], "historyLength": 0})["result"])

    def test_cancel(self):
        task = call("SendMessage", message(configuration={"returnImmediately": True}))["result"]["task"]
        self.assertEqual(call("CancelTask", {"id": task["id"]})["result"]["status"]["state"], "TASK_STATE_CANCELED")
        time.sleep(0.4)
        t = call("GetTask", {"id": task["id"]})["result"]
        self.assertEqual(t["status"]["state"], "TASK_STATE_CANCELED")
        self.assertNotIn("artifacts", t)
        self.assertEqual(call("CancelTask", {"id": task["id"]})["error"]["code"], -32002)

    def test_errors(self):
        self.assertEqual(call("GetTask", {"id": "nope"})["error"]["code"], -32001)
        self.assertEqual(call("message/send", {})["error"]["code"], -32601)
        self.assertEqual(a2a_lab.rpc("{bad", "1.0")["error"]["code"], -32700)
        self.assertEqual(call("GetTask", {"id": "x"}, version="")["error"]["code"], -32009)  # no header = 0.3
        bad_role = message(); bad_role["message"]["role"] = "ROLE_AGENT"
        self.assertEqual(call("SendMessage", bad_role)["error"]["code"], -32602)
        url_part = message(); url_part["message"]["parts"] = [{"url": "http://x"}]
        self.assertEqual(call("SendMessage", url_part)["error"]["code"], -32005)


if __name__ == "__main__":
    unittest.main()
