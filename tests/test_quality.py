"""Check Figma page coverage, snapshot integrity and offline lookup."""
import csv
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REFS = ROOT / "ecommerce-image" / "references"
sys.path.insert(0, str(REFS.parent / "scripts"))
from find_board import key, matches, url


class AtlasTests(unittest.TestCase):
    def test_page_and_node_coverage(self):
        by_page = {}
        seen = set()
        with (REFS / "boards.tsv").open(encoding="utf-8") as f:
            for record in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
                node = record["node_id"]
                self.assertRegex(node, r"^(?:I\d+:\d+;)?\d+:\d+$")
                self.assertRegex(record["size"], r"^\d+x\d+$")
                self.assertNotIn(node, seen)
                seen.add(node)
                by_page.setdefault(int(record["page"]), set()).add(node)
        atlas = (REFS / "atlas.md").read_text()
        rows = [line for line in atlas.splitlines() if re.match(r"^\| \d+ \|", line)]
        self.assertEqual(len(rows), 60)
        self.assertEqual(len(by_page), len(rows))
        pages, samples = set(), set()
        for i, row in enumerate(rows, 1):
            self.assertTrue(row.startswith(f"| {i} |"))
            self.assertEqual(len(by_page[i]), int(row.split("|")[3].strip()))
            links = [s.replace("-", ":") for s in re.findall(r"node-id=(\d+-\d+)", row)]
            self.assertNotIn(links[0], pages)
            pages.add(links[0])
            self.assertGreater(len(links), 1)
            self.assertTrue(set(links[1:]).issubset(by_page[i]))
            samples.update(links[1:])
            self.assertTrue(row.split("|")[-2].strip())
        self.assertEqual(len(samples), 119)
        detail = (REFS / "art-direction.md").read_text()
        nodes = {s.replace("-", ":") for s in re.findall(r"node-id=(\d+-\d+)", detail)} - pages
        self.assertEqual(len(nodes), 17)
        self.assertEqual(len(nodes | samples), 136)
        self.assertTrue(nodes.issubset(seen))
        self.assertIn(f"{len(seen):,}", atlas)
        self.assertEqual(len(seen), 10469)

    def test_specific_combination(self):
        rows = list(matches(["大白罐", "身体油"], 54, "750×1000"))
        self.assertIn("7085:1655", {r["node_id"] for r in rows})
        self.assertTrue(all(r["size"] == "750x1000" and r["page"] == "54" for r in rows))
        self.assertEqual(key("550Ｇ × 2"), key("550g*2"))
        self.assertTrue(url("7085:1655").endswith("node-id=7085-1655"))
        self.assertEqual(list(matches(["不存在的测试款式"])), [])


if __name__ == "__main__":
    unittest.main()
