"""Tests of the A2A agent (a2a_lab.py): the JSON-RPC methods, the task states and the errors. No network."""
import json, os, sys, tempfile, time, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import a2a_lab

a2a_lab.ECHO_DELAY = 0.05
a2a_lab.TOKEN_FILE = os.path.join(tempfile.mkdtemp(), "a2a-token.json")  # never the real file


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


class TokenTest(unittest.TestCase):
    def tearDown(self):
        a2a_lab.revoke_token()

    def test_no_token_made(self):
        a2a_lab.revoke_token()
        self.assertFalse(a2a_lab.token_state()["set"])
        self.assertIn("no token", a2a_lab.check_auth("Bearer anything"))

    def test_generate_check_revoke(self):
        token = a2a_lab.generate_token()
        self.assertTrue(token.startswith("a2a_"))
        self.assertIsNone(a2a_lab.check_auth(f"Bearer {token}"))
        self.assertIsNone(a2a_lab.check_auth(f"bearer {token}"))  # the scheme name is not case-sensitive
        self.assertIsNotNone(a2a_lab.check_auth(None))
        self.assertIsNotNone(a2a_lab.check_auth(f"Basic {token}"))
        self.assertIsNotNone(a2a_lab.check_auth("Bearer a2a_wrong"))
        with open(a2a_lab.TOKEN_FILE) as f:
            self.assertNotIn(token, f.read())  # only the hash is kept
        self.assertEqual(a2a_lab.token_state()["hint"], token[-4:])
        new = a2a_lab.generate_token()
        self.assertIsNotNone(a2a_lab.check_auth(f"Bearer {token}"))  # a new token stops the old one
        self.assertIsNone(a2a_lab.check_auth(f"Bearer {new}"))
        a2a_lab.revoke_token()
        self.assertIsNotNone(a2a_lab.check_auth(f"Bearer {new}"))

    def test_card_declares_bearer(self):
        c = a2a_lab.card()
        self.assertEqual(c["securitySchemes"]["bearer"]["httpAuthSecurityScheme"]["scheme"], "Bearer")
        self.assertIn("bearer", c["securityRequirements"][0]["schemes"])


if __name__ == "__main__":
    unittest.main()
