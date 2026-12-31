import csv
from collections import Counter
from pathlib import Path
import re
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "design" / "scripts"))
from find_board import REFS, density, features, filter_rows, matches, rank


class ProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = features()
        cls.by_id = {r["node_id"]: r for r in matches([])}

    def test_every_candidate_once(self):
        with (REFS / "features.tsv").open() as f:
            records = list(csv.DictReader(f, delimiter="\t"))
        self.assertEqual(len(records), len(self.data))
        self.assertEqual(self.data.keys(), self.by_id.keys())
        self.assertEqual(Counter(map(density, self.data.values())),
                         {"疏": 4834, "中": 2547, "密": 2806, "未知": 282})
        for f in self.data.values():
            self.assertTrue(all(v >= 0 for v in f.values()))
            self.assertLessEqual(f["fine"], f["chars"])
            self.assertLessEqual(f["mixed"], f["layers"])
            self.assertTrue({f[k] for k in ("price", "gift", "note")} <= {0, 1})

    def test_same_name_different_gifts(self):
        ref = self.by_id["6398:28570"]
        rows = list(filter_rows(matches(["大白罐", "1100g"], 52, "800×800"),
                                self.data, "礼盒", "密", ("赠品", "注释")))
        self.assertEqual(len(rows), 10)
        rows.sort(key=lambda r: rank(r, ref, self.data))
        self.assertEqual(rows[0], ref)
        self.assertEqual(rows[1]["node_id"], "6513:1475")
        self.assertIn(self.by_id["6833:7429"], rows)
        self.assertEqual(self.data[ref["node_id"]]["fine"], 371)
        self.assertFalse(list(filter_rows(rows, self.data, "雪景")))

    def test_cli_excludes_self(self):
        args = [sys.executable, "-B", str(REFS.parent / "scripts/find_board.py"), "大白罐",
                "--page", "52", "--details", "--similar"]
        p = subprocess.run(args + ["6398-28570"], capture_output=True, text=True, check=True)
        self.assertNotIn("6398-28570", p.stdout)
        self.assertIn("6513-1475", p.stdout)
        self.assertEqual(subprocess.run(args + ["0:0"], capture_output=True).returncode, 2)

    def test_benchmark(self):
        doc = (ROOT / "tests/benchmark.md").read_text()
        rows = re.findall(r"^\| B(\d+) \| \[([\d:]+)\]\(.*?node-id=([\d-]+)\) \| (\S+) \|", doc, re.M)
        self.assertEqual([int(r[0]) for r in rows], list(range(1, 21)))
        self.assertEqual(len({r[1] for r in rows}), 20)
        self.assertEqual(Counter(r[-1] for r in rows),
                         dict(日常=3, 双件=3, 混合=3, 双11=3, 夏季=2, 冬季=2, 赠品=2, 竖版=2))
        for _, node, link, category in rows:
            self.assertEqual(node.replace(":", "-"), link)
            self.assertEqual(self.by_id[node]["size"], "750x1000" if category == "竖版" else "800x800")
        self.assertEqual(rows[11][1], "6398:28570")


if __name__ == "__main__":
    unittest.main()
