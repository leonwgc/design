import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "design" / "scripts"
sys.path.insert(0, str(SCRIPTS))
from review import evaluate, rank, template, panel


def sample():
    return {"baseline": [30, 17, 14, 14, 9, 9], "candidate": [30, 19, 14, 14, 9, 9],
            "checks": dict.fromkeys("identity terms text size thumbnail".split(), "ok")}


class PanelTests(unittest.TestCase):
    def setUp(self):
        self.rows = [[{"id": name, "review": sample()} for name in names]
                     for names in ("AB", "BA")]

    def test_ties_and_new_defect(self):
        self.assertEqual(panel(self.rows)["leaders"], ["A", "B"])
        self.rows[1][1]["review"]["checks"]["text"] = "wrong"
        self.assertEqual(panel(self.rows)["leaders"], ["B"])
        self.assertEqual(panel(self.rows)["changed"], ["A"])

    def test_order_flip_is_not_a_win(self):
        for ballot in self.rows:
            ballot[0]["review"]["candidate"][1] = 20
        self.assertFalse(panel(self.rows)["leaders"])
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "panel.json"
            path.write_text(json.dumps(self.rows))
            result = subprocess.run([sys.executable, "-B", str(SCRIPTS / "review.py"),
                                     "--panel", str(path)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertEqual(json.loads(result.stdout)["leaders"], [])

    def test_reject_mismatched_or_duplicate_inputs(self):
        for bad in ([], self.rows[:1], self.rows * 2, [self.rows[0]] * 2,
                    [self.rows[0], [self.rows[1][0]] * 2]):
            with self.assertRaises(ValueError):
                panel(bad)
        for row in self.rows[1]:
            row["review"]["baseline"][1] -= 1
        with self.assertRaises(ValueError):
            panel(self.rows)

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

    def test_specialist_checks_cannot_be_skipped(self):
        for task, fields in {
            "poster": "brand hierarchy", "edit": "requested boundary protected",
            "series": "items props alignment style", "line": "structure perspective strokes",
            "colorize": "structure palette material lighting",
            "gallery": "purpose evidence distinct", "detail": "purpose evidence sequence seams",
            "stage": "empty placement light", "brand": "brand scope exclusions",
            "fidelity": "shape closure logo label volume relative_size",
            "retouch": "texture reflections contact perspective hierarchy",
            "palette": "balance product_color contrast", "locked": "registration outside inside",
            "mobile": "crop overlay readable", "ab": "one_change controls",
        }.items():
            with self.subTest(task=task):
                case = template([task])
                expected = {"quality", "reference", *sample()["checks"], *fields.split()}
                self.assertEqual(case["checks"], dict.fromkeys(expected, "unknown"))
                case["checks"] = dict.fromkeys(expected, "ok")
                self.assertEqual(evaluate(case), {"score": None, "blocks": [], "result": "pass"})
                for field in expected:
                    del case["checks"][field]
                    self.assertEqual(evaluate(case)["blocks"], [field + ":unknown"])
                    case["checks"][field] = "ok"

    def test_rank_blocks_regressions_and_keeps_ties(self):
        bad = sample()
        bad["candidate"] = [30, 20, 15, 15, 10, 10]
        bad["checks"]["text"] = "unknown"
        ranked = rank({"A": sample(), "B": bad, "C": sample()})
        self.assertEqual(ranked["leaders"], ["A", "C"])
        self.assertEqual(ranked["reviews"]["A"]["delta"]["photo"], 2)
        self.assertEqual(rank({"A": bad, "B": bad})["leaders"], [])
        for other in (dict(sample(), baseline=None), template(["poster"]), template(["hero","edit"])):
            with self.assertRaises(ValueError):
                rank({"A": sample(), "B": other})

    def test_train_repair_needs_all_roles_and_verified_labels(self):
        case = template(["poster", "line", "edit", "series"])
        checks = case["checks"]
        checks.update(dict.fromkeys(checks, "ok"))
        checks.update(identity="unknown", props="wrong", requested="wrong", boundary="wrong")
        self.assertEqual(set(evaluate(case)["blocks"]),
                         {"identity:unknown", "props:wrong", "requested:wrong", "boundary:wrong"})
        checks.update(props="ok", requested="ok", boundary="ok", protected="wrong")
        self.assertEqual(evaluate(case)["blocks"], ["identity:unknown", "protected:wrong"])
        checks["protected"] = "ok"
        self.assertEqual(evaluate(case)["blocks"], ["identity:unknown"])

    def test_ab_hero_with_brand_and_mobile_checks(self):
        case = template(["hero", "poster", "brand", "mobile", "ab"])
        case.update(candidate=[30, 20, 15, 15, 10, 10], baseline=sample()["baseline"])
        checks = case["checks"]
        checks.update(dict.fromkeys(checks, "ok"))
        checks.update(one_change="wrong", overlay="unknown", brand="wrong")
        self.assertEqual(evaluate(case), {
            "score": 100, "result": "preview",
            "blocks": ["brand:wrong", "overlay:unknown", "one_change:wrong"]})

    def test_full_hero_edit_requires_scores_and_protected_regions(self):
        case = template(["hero", "edit"])
        case["checks"] = dict.fromkeys(case["checks"], "ok")
        self.assertEqual(evaluate(case)["blocks"], ["baseline:unknown", "candidate:unknown"])
        case.update(candidate=[30, 20, 15, 15, 10, 10], baseline=sample()["baseline"])
        case["checks"]["protected"] = "wrong"
        self.assertEqual(evaluate(case)["blocks"], ["protected:wrong"])
        case["checks"]["protected"] = "ok"
        case["candidate"][5] = 8
        self.assertEqual(evaluate(case)["blocks"], ["type:lower"])

    def test_bad_tasks_and_stray_scores_are_rejected(self):
        for tasks in ([], ["web"], "line", None, ["line", "line"], [[]]):
            with self.assertRaises(ValueError):
                evaluate({"tasks": tasks})
        for case in (dict(template(["poster"]), candidate=sample()["candidate"]),
                     dict(sample(), task="edit"), {"tasks": ["edit"], "checks": {"props": "ok"}},
                     {"tasks": ["series"], "checks": {"items": "skip"}}):
            with self.assertRaises(ValueError):
                evaluate(case)

    def test_cli_template_is_not_a_pass(self):
        cmd = [sys.executable, "-B", str(SCRIPTS / "review.py")]
        result = subprocess.run(cmd + ["--template", "colorize", "series"],
                                capture_output=True, check=True)
        case = json.loads(result.stdout)
        self.assertEqual(case, template(["colorize", "series"]))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "check.json"
            path.write_text(json.dumps(case))
            result = subprocess.run(cmd + [str(path)], capture_output=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn("palette:unknown", json.loads(result.stdout)["blocks"])


if __name__ == "__main__":
    unittest.main()
