"""Exercise catalogue selection, comparisons and shipped command-line examples."""
from copy import deepcopy
import csv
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
from compare import ab, peers
from ideas import CATALOG, shortlist
from review import evaluate, template


def example(mode):
    doc = (SKILL / "references/comparison.md").read_text(encoding="utf-8")
    examples = re.findall(r"```json\n(.*?)\n```", doc, re.S)
    return json.loads(examples[0 if mode == "peers" else 1])


class IdeaTests(unittest.TestCase):
    def test_all_entries_have_distinct_usable_layouts(self):
        with CATALOG.open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f, delimiter="\t"))
        self.assertEqual(len(rows), 104)
        for field in ("name", "scene", "risk"):
            self.assertEqual(len({row[field] for row in rows}), len(rows))
        self.assertEqual(len({row["category"] for row in rows}), 9)
        self.assertEqual(len({row["id"] for row in rows}), len(rows))
        self.assertEqual(len({row["method"] for row in rows}), 10)
        for row in rows:
            self.assertEqual(set(row), {"id", "events", "counts", "layouts", "method", "name", "scene", "risk", "category"})
            self.assertTrue(all(row.values()))
            self.assertLessEqual(set(row["layouts"].split("|")), {"方", "横", "竖"})
            self.assertTrue(all(int(n) > 0 for n in row["counts"].split("|")))
            results = shortlist(row["events"].split("|")[0], int(row["counts"].split("|")[0]),
                                row["layouts"].split("|")[0], limit=len(rows), category=row["category"])
            self.assertIn(row, results)

    def test_exclusions_aliases_and_no_fallback(self):
        ideas = shortlist("年货节", 3, "竖", ["列车"])
        self.assertEqual([i["id"] for i in ideas], ["02", "03", "04"])
        self.assertEqual(len({i["method"] for i in ideas}), 3)
        self.assertEqual(shortlist("双１１", 4, "方"), shortlist("双十一", 4, "方"))
        self.assertEqual(shortlist("年货节", 3, "横", ["列车", "建筑空间", "雪桥"], category="通用"), [])
        self.assertEqual(ideas, shortlist("新春", 3, "竖", ["火车"]))
        self.assertEqual(shortlist("春节", 3, "竖", keep=["火车"])[0]["id"], "01")
        self.assertEqual(shortlist("新年", 6, "横", category="食品")[0]["name"], "团圆转盘")
        with self.assertRaises(ValueError):
            shortlist("春节", 3, "竖", avoid=["车厢"], keep=["列车"])
        with self.assertRaises(ValueError):
            shortlist("春节", 3, "竖", category="未知品类")
        self.assertEqual(len(shortlist("年货节", 6, "横")), 3)
        self.assertEqual(shortlist("不存在的活动", 1, "方"), [])

    def test_cli_success_empty_and_invalid(self):
        cmd = [sys.executable, "-B", str(SCRIPTS / "ideas.py"), "春节", "--layout", "竖",
               "--avoid", "列车", "--limit", "2", "--count"]
        for number, code in (("3", 0), ("10", 1), ("0", 2)):
            p = subprocess.run([*cmd, number], capture_output=True)
            self.assertEqual(p.returncode, code, p.stderr)
            if code == 0:
                self.assertEqual([row["id"] for row in json.loads(p.stdout)], ["02", "03"])


class ComparisonTests(unittest.TestCase):
    def test_scope_and_unknown_evidence(self):
        data = example("peers")
        result = peers(data)
        self.assertEqual(result["included"], ["图2"])
        self.assertEqual(result["excluded"], [{"source": "图3", "scope": ["slot"]}])
        self.assertEqual(result["counts"]["proof"], {"容量标注": 1})
        data["peers"].append(dict(data["peers"][0], source="图4", proof=None))
        result = peers(data)
        self.assertEqual(result["result"], "incomplete")
        self.assertEqual(result["counts"]["proof"], {"容量标注": 1})
        self.assertEqual(result["missing"], [{"source": "图4", "field": "proof"}])

    def test_incompatible_and_unknown_scopes_are_not_pooled(self):
        for field in ("ratio", "phase", "slot", "category", "band"):
            data = example("peers")
            data["own"][field] = None
            data["peers"][0][field] = None
            with self.subTest(field=field):
                self.assertEqual(peers(data)["included"], [])
                self.assertEqual(peers(data)["result"], "incomplete")

    def test_close_ratio_for_peers_only(self):
        data = example("peers")
        data["own"]["ratio"] = "9:16"
        data["peers"][0]["ratio"] = "941x1672"
        self.assertEqual(peers(data)["near"][0]["source"], "图2")
        self.assertFalse(peers(data, 0)["included"])
        for n in (True, float("nan"), 0.02, -1):
            with self.assertRaises(ValueError):
                peers(data, n)
        case = example("ab")
        case["A"]["ratio"], case["B"]["ratio"] = "9:16", "941x1672"
        self.assertEqual(ab(case)["unplanned"], ["ratio"])

    def test_measurements_only_normalize_trailing_zeros(self):
        data = example("ab")
        data["B"]["scale"] = "高占60.0%"
        data["A"]["angle"], data["B"]["angle"] = "45.0°", "45°"
        self.assertEqual(ab(data)["result"], "comparable")
        data["B"].update(scale="高占60.1%", price="129.0元/只")
        data["A"]["copy"], data["B"]["copy"] = "省60%", "省60.0%"
        self.assertEqual(ab(data)["unplanned"], ["price", "copy", "scale"])

    def test_duplicate_sample_does_not_get_an_extra_vote(self):
        data = example("peers")
        data["peers"].append(deepcopy(data["peers"][0]))
        with self.assertRaises(ValueError):
            peers(data)

    def test_changed_price_and_props_block_a_high_score(self):
        data = example("ab")
        self.assertEqual(ab(data)["result"], "comparable")
        data["B"].update(price="99元/只", props="礼盒")
        result = ab(data)
        self.assertEqual(result["unplanned"], ["price", "props"])
        case = template(["hero", "ab"])
        case["baseline"] = case["candidate"] = [30, 20, 15, 15, 10, 10]
        case["checks"] = dict.fromkeys(case["checks"], "ok")
        case["checks"].update(result["checks"])
        self.assertEqual(evaluate(case)["blocks"], ["one_change:wrong", "controls:wrong"])

    def test_plan_missed_no_change_or_unknown_control(self):
        data = example("ab")
        for color in ("浅蓝", "红色"):
            data["B"]["background"] = color
            self.assertEqual(ab(data)["off_plan"], ["B"])
            self.assertEqual(ab(data)["checks"]["one_change"], "wrong")
        data["B"].update(background="深蓝", lighting="待核")
        self.assertEqual(ab(data)["checks"]["controls"], "unknown")
        del data["B"]["background"]
        self.assertEqual(ab(data)["checks"]["one_change"], "unknown")

    def test_cannot_choose_price_or_reuse_source(self):
        for change in ({"variable": "price"}, {"planned": {"A": "浅蓝", "B": "浅蓝"}},
                       {"B": example("ab")["A"]}, {"planned": None}):
            with self.assertRaises(ValueError):
                ab(dict(example("ab"), **change))

    def test_cli_examples_and_exit_codes(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "case.json"
            for mode in ("peers", "ab"):
                data = example(mode)
                partial = deepcopy(data)
                if mode == "peers":
                    partial["peers"] = []
                else:
                    partial["B"]["offer"] = None
                for case, code in ((data, 0), (partial, 1), ({}, 2)):
                    path.write_text(json.dumps(case), encoding="utf-8")
                    p = subprocess.run([sys.executable, "-B", str(SCRIPTS / "compare.py"), mode, str(path)],
                                       capture_output=True, cwd=folder)
                    self.assertEqual(p.returncode, code, p.stderr)
