"""Find Figma candidates from the local snapshot. No network or image calls."""
import argparse
import csv
from pathlib import Path
import re
from unicodedata import normalize
from urllib.parse import quote

REFS = Path(__file__).resolve().parents[1] / "references"
INDEX = REFS / "boards.tsv"
FILE = "https://www.figma.com/design/Ean43c5qoOjg2rBgw9shDf"
SIGNALS = {"赠品": "gift", "价格": "price", "注释": "note"}
STYLES = {
    "水线": (4, 46, 48, 49), "礼盒": (15, 16, 51, 52), "绒面": (50,),
    "网格": (9, 11, 19, 34), "雪景": (53, 55, 56, 57, 60),
    "纸卡": (31, 33, 54), "斜面": (20, 28, 29, 38, 39, 40, 41, 52),
    "七夕": (8, 10, 45), "暖叶": (12, 47), "票券": (17, 18),
    "双11": (14, 15, 16, 17, 18, 50, 51, 52),
}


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


def features():
    with (REFS / "features.tsv").open(encoding="utf-8") as src:
        return {r["node_id"]: {k: int(v) for k, v in r.items() if k != "node_id"}
                for r in csv.DictReader(src, delimiter="\t")}


def density(f):
    if not f["layers"]:
        return "未知"
    if f["note"] or f["fine"] >= 40 or f["chars"] >= 300:
        return "密"
    return "中" if f["chars"] >= 110 else "疏"


def filter_rows(rows, data, style=None, level=None, signals=()):
    for row in rows:
        if style and int(row["page"]) not in STYLES[style]:
            continue
        f = data[row["node_id"]]
        if level and density(f) != level:
            continue
        if all(f[SIGNALS[s]] for s in signals):
            yield row


def rank(row, target, data):
    # Prefer like formats and same name, then signals, then approximate density.
    a, b = data[row["node_id"]], data[target["node_id"]]
    return (row["size"] != target["size"], key(row["name"]) != key(target["name"]),
            sum(a[k] != b[k] for k in SIGNALS.values()), density(a) != density(b),
            row["page"] != target["page"], abs(a["chars"] - b["chars"]),
            abs(a["images"] - b["images"]))


def url(node):
    return FILE + "?node-id=" + quote(node.replace(":", "-"), safe="-")


def main():
    parser = argparse.ArgumentParser(description="只读查询。页面风格与结构线索不能证明版本或内容相同。")
    parser.add_argument("terms", nargs="*", help="画板名称中的关键词，多个条件同时匹配")
    parser.add_argument("--size", help="例如 800x800 或 750×1000")
    parser.add_argument("--page", type=int, choices=range(1, 61), metavar="1–60")
    parser.add_argument("--limit", type=int, default=12)
    parser.add_argument("--style", choices=STYLES, help="按页面观察缩小范围")
    parser.add_argument("--density", choices=("疏", "中", "密", "未知"))
    parser.add_argument("--signal", action="append", choices=SIGNALS, default=[])
    parser.add_argument("--similar", help="以指定节点 ID 找其他结构相似画板，不含自身")
    parser.add_argument("--details", action="store_true", help="附文字量与结构线索")
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit 必须为正数")
    if args.size and not re.fullmatch(r"[1-9]\d*x[1-9]\d*", key(args.size)):
        parser.error("请给出宽和高，例如 750x1000")
    data = features()
    results = list(filter_rows(matches(args.terms, args.page, args.size), data,
                               args.style, args.density, args.signal))
    order = "原页面图层顺序"
    if args.similar:
        node = args.similar.replace("-", ":")
        ref = next((r for r in matches([]) if r["node_id"] == node), None)
        if not ref:
            parser.error("参考节点不在索引中")
        results = [r for r in results if r["node_id"] != node]
        results.sort(key=lambda r: rank(r, ref, data))
        order = "结构近似程度"
    print(f"共 {len(results)} 条候选，按{order}显示前 {min(args.limit, len(results))} 条。")
    for r in results[:args.limit]:
        values = [r["page"], r["name"], r["size"], url(r["node_id"])]
        if args.details:
            f = data[r["node_id"]]
            cues = [s for s, k in SIGNALS.items() if f[k]]
            values += [density(f), f"非空白字符 {f['chars']}，细字 {f['fine']}",
                       "线索 " + ("、".join(cues) or "待看原图")]
        print(*values, sep="\t")


if __name__ == "__main__":
    main()
