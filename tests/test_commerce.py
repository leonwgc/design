"""Exercise the distributed examples, per-SKU reconciliation and display geometry."""
from copy import deepcopy
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1] / "design"
SCRIPTS = SKILL / "scripts"
sys.path.insert(0, str(SCRIPTS))
from batch import evaluate_batch, make_record
from review import template
from viewport import inspect_view
from test_pixels import fixture, JPEG, WEBP


def example(guide):
    doc = (SKILL / "references" / (guide + ".md")).read_text(encoding="utf-8")
    return json.loads(re.search(r"```json\n(.*?)\n```", doc, re.S).group(1))


def reviewed():
    record = make_record(example("merchandising"))
    for index, row in enumerate(record["outputs"]):
        row["file"] = f"out/{index}.png"
        row["source"] = record["products"][row["sku"]]
        case = row["review"]
        case["checks"] = dict.fromkeys(case["checks"], "ok")
        if "hero" in case["tasks"]:
            case["baseline"] = [30, 17, 14, 14, 9, 9]
            case["candidate"] = [30, 19, 14, 14, 9, 9]
    return record


class BatchTests(unittest.TestCase):
    def test_file_checks_are_opt_in_and_detect_renamed_duplicates(self):
        data = reviewed()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "out").mkdir()
            a, b, c = [root / row["file"] for row in data["outputs"]]
            a.write_bytes(fixture())
            b.write_bytes(a.read_bytes())
            self.assertEqual(evaluate_batch(data)["matched"], 3)
            result = evaluate_batch(data, root=root)
            self.assertEqual(result["distinct_files"], 1)
            self.assertEqual(result["matched"], 0)
            self.assertEqual([row["blocks"] for row in result["issues"]],
                             [["file:identical"], ["file:identical"], ["file:missing"]])
            b.write_bytes(JPEG)
            c.write_bytes(WEBP)
            self.assertEqual(evaluate_batch(data, root=root)["matched"], 3)
            for image in (a, b, c):
                image.write_bytes(image.read_bytes()[:-1])
            self.assertEqual([r["blocks"] for r in evaluate_batch(data, root=root)["issues"]],
                             [["file:format"]] * 3)

    def test_file_checks_reject_links_paths_empty_and_non_image_files(self):
        data = reviewed()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "blank.png").touch()
            (root / "file.png").write_bytes(b"just a text file")
            (root / "link").symlink_to(root, target_is_directory=True)
            for file, reason in (("blank.png", "empty"), ("file.png", "format"),
                                 ("link/file.png", "link"), ("../out.png", "outside"),
                                 ("/tmp/out.png", "outside"), (r"C:\out.png", "outside")):
                data["outputs"][0]["file"] = file
                with self.subTest(file=file):
                    self.assertEqual(evaluate_batch(data, root=root)["issues"][0]["blocks"],
                                     ["file:" + reason])

    def test_sparse_plan_and_unfilled_templates(self):
        data = make_record(example("merchandising"))
        pairs = [(o["sku"], o["shot"]) for o in data["outputs"]]
        self.assertEqual(pairs, [("青款", "首图"), ("白款", "首图"), ("青款", "开盖细节")])
        self.assertTrue(all(o["source"] == "" for o in data["outputs"]))
        self.assertEqual(data["outputs"][0]["review"]["tasks"], ["hero", "gallery", "mobile", "series"])
        self.assertEqual(evaluate_batch(data)["matched"], 0)
        self.assertEqual(evaluate_batch(reviewed()), {
            "expected": 3, "recorded": 3, "matched": 3, "issues": [], "result": "consistent"})

    def test_missing_and_extra_do_not_cancel_each_other(self):
        data = reviewed()
        data["outputs"][2]["sku"] = "白款"
        result = evaluate_batch(data)
        self.assertEqual(result["recorded"], result["expected"])
        self.assertEqual(result["matched"], 2)
        self.assertEqual([i["blocks"] for i in result["issues"]], [["unplanned"], ["missing"]])

    def test_source_cannot_be_assumed_and_plan_stays_independent(self):
        plan = example("merchandising")
        data = make_record(plan)
        data["shots"].pop("开盖细节")
        with self.assertRaisesRegex(ValueError, "original plan"):
            evaluate_batch(data, plan)
        data = reviewed()
        data["outputs"][0]["source"] = ""
        self.assertEqual(evaluate_batch(data, plan)["issues"][0]["blocks"], ["source:unknown"])

    def test_wrong_source_and_review_regression_affect_only_their_own_items(self):
        data = reviewed()
        first, second, _ = data["outputs"]
        first["source"] = second["source"]
        second["review"]["checks"]["text"] = "unknown"
        second["review"]["candidate"][0] = 29
        result = evaluate_batch(data)
        self.assertEqual(result["matched"], 1)
        self.assertEqual(result["issues"][0]["blocks"], ["source:mismatch"])
        self.assertEqual(result["issues"][1]["blocks"], ["product:lower", "text:unknown"])

    def test_repeated_key_and_equivalent_file_paths(self):
        data = reviewed()
        data["outputs"][1]["file"] = r"OUT\folder\..\0.PNG"
        result = evaluate_batch(data)
        self.assertEqual(result["matched"], 1)
        self.assertTrue(all("file:reused" in issue["blocks"] for issue in result["issues"]))
        extra = deepcopy(data["outputs"][2])
        extra["file"] = "new.png"
        data["outputs"].append(extra)
        self.assertEqual(evaluate_batch(data)["matched"], 0)
        self.assertEqual(evaluate_batch(data)["issues"][-1]["blocks"], ["duplicate"])

    def test_cannot_drop_hero_review(self):
        data = reviewed()
        lighter = template(["series"])
        lighter["checks"] = dict.fromkeys(lighter["checks"], "ok")
        data["outputs"][0]["review"] = lighter
        self.assertEqual(evaluate_batch(data)["issues"][0]["blocks"], ["tasks:mismatch"])

    def test_bad_plan_or_duplicate_scope(self):
        for skus in ([], ["白款", "白款"], ["不存在"], [None], "青款", ["青款"]):
            plan = example("merchandising")
            plan["shots"]["首图"]["skus"] = skus
            with self.subTest(skus=skus), self.assertRaises(ValueError):
                make_record(plan)
        with self.assertRaises(ValueError):
            make_record(reviewed())
        with self.assertRaises(ValueError):
            make_record({"products": {}, "shots": {}})


class ViewportTests(unittest.TestCase):
    def test_footnote_obscured_despite_good_crop(self):
        view = example("production")
        self.assertEqual(inspect_view(view), {"clipped": [], "covered": {"脚注": ["工具条"]}})
        view["regions"]["脚注"] = [60, 925, 810, 970]
        self.assertEqual(inspect_view(view), {"clipped": [], "covered": {}})

    def test_clipping_and_more_than_one_overlay(self):
        view = example("production")
        view["overlays"]["角标"] = [800, 980, 900, 1050]
        view["regions"]["标题"][1] = 149
        self.assertEqual(inspect_view(view), {"clipped": ["标题"], "covered": {"脚注": ["工具条", "角标"]}})

    def test_bad_geometry_or_missing_inputs(self):
        for overrides in ({"canvas": [True, 1200]}, {"canvas": [0, 20]}, {"visible": [-1, 0, 4, 5]},
                          {"regions": {}}, {"regions": {"X": [2, 4, 2, 6]}},
                          {"overlays": {"X": [1, 5, 6, 7]}}, {"regions": {"X": [1, 2.5, 4, 6]}}):
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                inspect_view(dict(example("production"), **overrides))
        view = example("production")
        del view["overlays"]
        with self.assertRaises(ValueError):
            inspect_view(view)


class CommerceCLITests(unittest.TestCase):
    def execute(self, tool, raw, code, *options):
        with tempfile.TemporaryDirectory() as folder:
            case = Path(folder) / "input.json"
            case.write_text(raw, encoding="utf-8")
            args = [sys.executable, "-B", str(SCRIPTS / tool), *options, str(case)]
            result = subprocess.run(args, capture_output=True, cwd=folder)
            self.assertEqual(code, result.returncode, result.stderr)
            self.assertEqual(case.read_text(encoding="utf-8"), raw)
            if code != 2:
                return json.loads(result.stdout)

    def test_documented_batch_and_mobile_cli(self):
        plan = example("merchandising")
        record = self.execute("batch.py", json.dumps(plan), 0, "--template")
        self.assertEqual(record, make_record(plan))
        self.assertEqual(self.execute("batch.py", json.dumps(record), 1)["matched"], 0)
        self.assertEqual(self.execute("batch.py", json.dumps(reviewed()), 0)["matched"], 3)
        view = example("production")
        self.assertEqual(self.execute("viewport.py", json.dumps(view), 1)["covered"], {"脚注": ["工具条"]})
        view["overlays"] = {}
        self.assertEqual(self.execute("viewport.py", json.dumps(view), 0)["covered"], {})

    def test_cli_compares_original_scope_even_if_record_is_self_consistent(self):
        with tempfile.TemporaryDirectory() as folder:
            original = Path(folder) / "plan.json"
            original.write_text(json.dumps(example("merchandising")), encoding="utf-8")
            data = reviewed()
            self.execute("batch.py", json.dumps(data), 0, "--plan", str(original))
            del data["shots"]["开盖细节"], data["outputs"][2]
            self.execute("batch.py", json.dumps(data), 0)
            self.execute("batch.py", json.dumps(data), 2, "--plan", str(original))

    def test_cli_checks_actual_files_only_under_an_explicit_root(self):
        with tempfile.TemporaryDirectory() as folder:
            raw = json.dumps(reviewed())
            result = self.execute("batch.py", raw, 1, "--root", folder)
            self.assertEqual(result["matched"], 0)
            self.assertEqual(result["distinct_files"], 0)
            self.execute("batch.py", raw, 2, "--root", folder, "--template")

    def test_duplicate_json_keys_are_not_silently_overwritten(self):
        data = reviewed()
        for tool, valid, field, extra in (
                ("batch.py", data, "file", '""'),
                ("viewport.py", example("production"), "overlays", "{}"),
                ("review.py", data["outputs"][0]["review"], "identity", '"wrong"')):
            with self.subTest(tool=tool):
                key = json.dumps(field) + ":"
                raw = json.dumps(valid).replace(key, key + extra + "," + key, 1)
                self.assertEqual(json.loads(raw), valid)
                self.execute(tool, raw, 2)
