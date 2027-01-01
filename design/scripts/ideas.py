"""Shortlist distinct compositions from the bundled creative catalogue."""
import argparse
import csv
import json
from pathlib import Path

if __package__:
    from .find_board import key
else:
    from find_board import key

CATALOG = Path(__file__).resolve().parents[1] / "references" / "ideas.tsv"


ALIASES = (
    ("火车", "列车", "车厢", "火车头", "蒸汽机车", "高铁"),
    ("行李箱", "旅行箱", "拉杆箱"), ("礼盒", "礼品盒", "礼物盒"),
    ("雪景", "积雪", "雪"), ("镜面", "镜子", "镜面反射"),
    ("花朵", "鲜花", "花瓣"), ("波浪", "海浪", "浪花"),
)
EVENTS = (("新春", "春节", "年货节", "新年"), ("双11", "双十一"),
          ("常规", "日常"), ("春天", "春季", "春日"), ("夏天", "夏季", "夏日"))


def terms(word, groups):
    word = key(word)
    return next((group for group in groups if word in group), (word,))


def shortlist(event, count, layout, avoid=(), limit=3, category=None, keep=()):
    if count < 1 or limit < 1 or not key(event):
        raise ValueError("Supply an event, positive item count and positive limit")
    forbidden = {t for word in avoid if key(word) for t in terms(word, ALIASES)}
    required = [terms(word, ALIASES) for word in keep if key(word)]
    if any(forbidden.intersection(group) for group in required):
        raise ValueError("An element cannot be required and excluded")
    events = set(terms(event, EVENTS))
    candidates = []
    categories = set()
    ideas, used = [], set()
    with CATALOG.open(encoding="utf-8", newline="") as src:
        for row in csv.DictReader(src, delimiter="\t"):
            categories.add(row["category"])
            if category and row["category"] not in ("通用", category):
                continue
            if events.isdisjoint(key(name) for name in row["events"].split("|")):
                continue
            if layout not in row["layouts"].split("|") or str(count) not in row["counts"].split("|"):
                continue
            words = key(" ".join(row[k] for k in ("name", "scene", "method")))
            if any(term in words for term in forbidden):
                continue
            if not all(any(t in words for t in group) for group in required):
                continue
            candidates.append(row)
    if category:
        if category not in categories:
            raise ValueError("Unknown category: " + category)
        candidates.sort(key=lambda row: row["category"] != category)
    rest = []
    for row in candidates:
        (rest if row["method"] in used else ideas).append(row)
        used.add(row["method"])
    return (ideas + rest)[:limit]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("event")
    parser.add_argument("--count", type=int, required=True, help="number of product units")
    parser.add_argument("--layout", choices=("竖", "方", "横"), required=True)
    parser.add_argument("--avoid", action="append", default=[])
    parser.add_argument("--keep", action="append", default=[])
    parser.add_argument("--category")
    parser.add_argument("--limit", type=int, default=3)
    args = parser.parse_args()
    try:
        rows = shortlist(args.event, args.count, args.layout, args.avoid, args.limit, args.category, args.keep)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(json.dumps(rows, ensure_ascii=False, indent=2))
    return 0 if rows else 1


if __name__ == "__main__":
    raise SystemExit(main())
