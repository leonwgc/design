"""Find candidate Figma nodes in the local snapshot. No network or image calls."""
import argparse
import csv
from pathlib import Path
import re
from unicodedata import normalize
from urllib.parse import quote

INDEX = Path(__file__).resolve().parents[1] / "references" / "boards.tsv"
FILE = "https://www.figma.com/design/Ean43c5qoOjg2rBgw9shDf"


def key(value):
    text = normalize("NFKC", value).casefold()
    return re.sub(r"\s+", "", text).replace("×", "x").replace("*", "x")


def matches(terms, page=None, size=None, index=INDEX):
    terms = [key(t) for t in terms if key(t)]
    with index.open(encoding="utf-8", newline="") as src:
        for row in csv.DictReader(src, delimiter="\t", quoting=csv.QUOTE_NONE):
            if page is not None and int(row["page"]) != page:
                continue
            if size and row["size"] != key(size):
                continue
            name = key(row["name"])
            if all(t in name for t in terms):
                yield row


def url(node):
    return FILE + "?node-id=" + quote(node.replace(":", "-"), safe="-")


def main():
    parser = argparse.ArgumentParser(description="只读查找画板候选。采用前请看实际画面。")
    parser.add_argument("terms", nargs="*", help="画板名称中的关键词，多个条件同时匹配")
    parser.add_argument("--size", help="例如 800x800 或 750×1000")
    parser.add_argument("--page", type=int, choices=range(1, 61), metavar="1–60")
    parser.add_argument("--limit", type=int, default=12)
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit 必须为正数")
    if args.size and not re.fullmatch(r"[1-9]\d*x[1-9]\d*", key(args.size)):
        parser.error("请给出宽和高，例如 750x1000")
    results = list(matches(args.terms, args.page, args.size))
    print(f"共 {len(results)} 条候选，按原页面图层顺序显示前 {min(args.limit, len(results))} 条。")
    for r in results[:args.limit]:
        print(r["page"], r["name"], r["size"], url(r["node_id"]), sep="\t")


if __name__ == "__main__":
    main()
