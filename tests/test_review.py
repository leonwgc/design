import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "design" / "scripts"
sys.path.insert(0, str(SCRIPTS))
from review import evaluate


def sample():
    return {"baseline": [30, 17, 14, 14, 9, 9], "candidate": [30, 19, 14, 14, 9, 9],
            "checks": dict.fromkeys("identity terms text size thumbnail".split(), "ok")}


class ReviewTests(unittest.TestCase):
    def test_meets_baseline(self):
        self.assertEqual(evaluate(sample()), {"result": "pass", "score": 95, "blocks": []})

    def test_score_cannot_override_regression_or_text(self):
        case = sample()
        case["candidate"] = [29, 20, 15, 15, 10, 10]
        case["checks"]["text"] = "wrong"
        self.assertEqual(evaluate(case)["blocks"], ["product:lower", "text:wrong"])

    def test_no_baseline_no_decision(self):
        case = sample()
        del case["baseline"], case["checks"]["identity"]
        case["checks"]["size"] = "unknown"
        self.assertEqual(evaluate(case)["blocks"],
                         ["baseline:unknown", "identity:unknown", "size:unknown"])

    def test_threshold_and_out_of_range(self):
        case = sample()
        case["candidate"] = case["baseline"] = [28, 17, 14, 13, 9, 8]
        self.assertEqual(evaluate(case)["blocks"], ["score:below90"])
        case["candidate"][0] += 1
        self.assertEqual(evaluate(case)["result"], "pass")
        for invalid in ([], [True] * 6, [30, 20, 15, 15, 11, 9], None):
            with self.assertRaises(ValueError):
                evaluate(dict(case, candidate=invalid))

    def test_cli(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "case.json"
            for case, code in [(sample(), 0), (dict(sample(), checks={}), 1), ({}, 2)]:
                path.write_text(json.dumps(case))
                p = subprocess.run([sys.executable, "-B", str(SCRIPTS / "review.py"), str(path)],
                                   capture_output=True, text=True)
                self.assertEqual(p.returncode, code, p.stderr)


if __name__ == "__main__":
    unittest.main()
