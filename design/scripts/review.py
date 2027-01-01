"""Validate recorded visual checks, without reading images or using the network."""
import argparse
import json
from pathlib import Path

AXES = ("product", "photo", "offer", "layout", "color", "type")
MAX = (30, 20, 15, 15, 10, 10)
CHECKS = ("identity", "terms", "text", "size", "thumbnail")
STATES = ("ok", "wrong", "unknown")
# Shared checks are required once, even for a single output with several roles.
TASKS = {
    "hero": (),
    "poster": ("brand", "hierarchy"),
    "edit": ("requested", "boundary", "protected"),
    "series": ("items", "props", "alignment", "style"),
    "line": ("structure", "perspective", "strokes"),
    "colorize": ("structure", "palette", "material", "lighting"),
    "gallery": ("purpose", "evidence", "distinct"),
    "detail": ("purpose", "evidence", "sequence", "seams"),
    "stage": ("empty", "placement", "light"),
    "brand": ("brand", "scope", "exclusions"),
    "mobile": ("crop", "overlay", "readable"),
    "ab": ("one_change", "controls"),
    "fidelity": ("shape", "closure", "logo", "label", "volume", "relative_size"),
    "retouch": ("texture", "reflections", "contact", "perspective", "hierarchy"),
    "palette": ("balance", "product_color", "contrast"),
    "locked": ("registration", "outside", "inside"),
}


def load_record(path):
    """Prevent later duplicate keys from silently replacing a check, SKU or rectangle."""
    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("Duplicate JSON key")
        return result

    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def required_checks(tasks):
    if (not isinstance(tasks, list) or not tasks
            or any(not isinstance(t, str) or t not in TASKS for t in tasks)
            or len(set(tasks)) != len(tasks)):
        raise ValueError("Expected distinct tasks from " + ", ".join(TASKS))
    keys = list(CHECKS)
    if "hero" not in tasks:
        keys.extend(("reference", "quality"))
    for task in tasks:
        keys.extend(TASKS[task])
    return tuple(dict.fromkeys(keys))


def template(tasks):
    case = {"tasks": tasks, "checks": dict.fromkeys(required_checks(tasks), "unknown")}
    if "hero" in tasks:
        case.update(baseline=None, candidate=None)
    return case


def scores(values):
    if (not isinstance(values, list) or len(values) != len(MAX)
            or any(type(v) is not int or not 0 <= v <= m for v, m in zip(values, MAX))):
        raise ValueError("Expected six integer scores within " + str(MAX))
    return sum(values)


def evaluate(case):
    """Old score sheets without tasks remain full hero reviews."""
    if not isinstance(case, dict):
        raise ValueError("Expected a review object")
    tasks = case.get("tasks", ["hero"])
    required = required_checks(tasks)
    if set(case) - {"tasks", "checks", "baseline", "candidate"}:
        raise ValueError("Unexpected review fields")
    checks = case.get("checks", {})
    if not isinstance(checks, dict) or set(checks) - set(required):
        raise ValueError("Unexpected review checks")
    blocks = []
    total = None
    if "hero" in tasks:
        base = case.get("baseline")
        if base is None:
            blocks.append("baseline:unknown")
        else:
            scores(base)
        candidate = case.get("candidate")
        if "tasks" in case and candidate is None:
            blocks.append("candidate:unknown")
        else:
            total = scores(candidate)
            if base is not None:
                blocks += [axis + ":lower" for axis, a, b in zip(AXES, base, candidate) if b < a]
    elif "baseline" in case or "candidate" in case:
        raise ValueError("Only hero reviews accept six-axis scores")
    for name in required:
        state = checks.get(name, "unknown")
        if state not in STATES:
            raise ValueError("Unexpected state for " + name)
        if state != "ok":
            blocks.append(name + ":" + state)
    if total is not None and total < 90:
        blocks.append("score:below90")
    return {"score": total, "blocks": blocks, "result": "preview" if blocks else "pass"}


def rank(records):
    """Compare completed hero sheets for the same brief and reference."""
    if not isinstance(records, dict) or len(records) < 2:
        raise ValueError("Expected at least two named reviews")
    common, rows = None, {}
    for name, case in records.items():
        if not isinstance(name, str) or not name.strip() or name.strip() != name:
            raise ValueError("Expected a candidate name")
        verdict = evaluate(case)
        tasks = set(case.get("tasks", ["hero"]))
        if "hero" not in tasks:
            raise ValueError("Ranking requires hero scores")
        scope = (tasks, case.get("baseline"))
        if common is not None and common != scope:
            raise ValueError("Compare the same tasks and baseline")
        common = scope
        if scope[1] is not None and case.get("candidate") is not None:
            verdict["delta"] = {axis: b - a for axis, a, b in
                                zip(AXES, scope[1], case["candidate"])}
        rows[name] = verdict
    eligible = [key for key, row in rows.items() if not row["blocks"]]
    eligible.sort(key=lambda key: -rows[key]["score"])
    leaders = [key for key in eligible if rows[key]["score"] == rows[eligible[0]]["score"]]
    return {"eligible": eligible, "leaders": leaders, "reviews": rows}


def panel(rounds):
    """Require the same leading candidates to survive both presentation orders."""
    if not isinstance(rounds, list) or len(rounds) != 2:
        raise ValueError("Expected two ordered ballots")
    cards, results = [], []
    for ballot in rounds:
        if not isinstance(ballot, list):
            raise ValueError("Expected an ordered ballot")
        records = {}
        for row in ballot:
            if (not isinstance(row, dict) or set(row) != {"id", "review"}
                    or not isinstance(row["id"], str) or row["id"] in records):
                raise ValueError("Expected unique candidate IDs and complete reviews")
            records[row["id"]] = row["review"]
        results.append(rank(records))
        cards.append(records)
    if list(cards[0]) != list(reversed(cards[1])):
        raise ValueError("Repeat the same candidates in reverse order")
    key = next(iter(cards[0]))
    first, second = (c[key] for c in cards)
    if (first.get("baseline") != second.get("baseline")
            or set(first.get("tasks", ["hero"])) != set(second.get("tasks", ["hero"]))):
        raise ValueError("Ballots must use the same reference and tasks")
    leaders = [k for k in results[0]["leaders"] if k in results[1]["leaders"]]
    changed = [k for k in cards[0] if cards[0][k] != cards[1][k]]
    return {"leaders": leaders, "changed": changed, "rounds": results}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("file", type=Path, nargs="?")
    group.add_argument("--rank", type=Path)
    group.add_argument("--panel", type=Path)
    group.add_argument("--template", nargs="+", choices=tuple(TASKS), help="print an unfilled review")
    args = parser.parse_args()
    try:
        if args.template:
            print(json.dumps(template(args.template), indent=2))
            return 0
        if args.rank or args.panel:
            result = panel(load_record(args.panel)) if args.panel else rank(load_record(args.rank))
            print(json.dumps(result, ensure_ascii=False))
            return 0 if result["leaders"] else 1
        verdict = evaluate(load_record(args.file))
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(verdict, ensure_ascii=False))
    return 1 if verdict["blocks"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
