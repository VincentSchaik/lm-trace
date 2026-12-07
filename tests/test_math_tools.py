"""Tests for the math tools of the Planning page: exact decimal arithmetic in server.py, run through tool_run.
Run: python3 -m unittest discover tests"""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import server


def run(op, a, b):
    return server.tool_run({"name": op, "kind": "builtin", "builtin": f"math_{op}"}, {"a": a, "b": b})


class MathTools(unittest.TestCase):
    def test_exact_results(self):
        # The task of the Planning page: (4.6 + 6.685) x 4 - 3.14 = 42, with no float error on the way.
        self.assertEqual(run("add", 4.6, 6.685)["result"], "11.285")
        self.assertEqual(run("multiply", "11.285", 4)["result"], "45.14")
        self.assertEqual(run("subtract", 45.14, 3.14)["result"], "42")
        self.assertEqual(run("divide", 10.5, 30)["result"], "0.35")
        self.assertEqual(run("subtract", 5, -3)["result"], "8")

    def test_plain_text_without_exponent(self):
        self.assertEqual(run("multiply", 1e10, 1e10)["result"], "100000000000000000000")
        self.assertEqual(run("divide", 1, 3)["result"], "0.3333333333333333333333333333")

    def test_errors_go_back_to_the_model(self):
        r = run("divide", 1, 0)
        self.assertFalse(r["ok"])
        self.assertIn("division by zero", r["result"])
        for bad in ("abc", None, True, "nan", "inf"):
            r = run("add", bad, 1)
            self.assertFalse(r["ok"], bad)
            self.assertIn("a must be", r["result"])

    def test_only_listed_builtins_run(self):
        r = server.tool_run({"name": "x", "kind": "builtin", "builtin": "os_system"}, {})
        self.assertFalse(r["ok"])


if __name__ == "__main__":
    unittest.main()
