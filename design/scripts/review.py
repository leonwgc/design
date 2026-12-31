"""Check a full six-axis hero review. No image reads, writes or network calls."""
import argparse
import json
from pathlib import Path

AXES = ("product", "photo", "offer", "layout", "color", "type")
MAX = (30, 20, 15, 15, 10, 10)
CHECKS = ("identity", "terms", "text", "size", "thumbnail")
STATES = ("ok", "wrong", "unknown")


def scores(values):
    if (not isinstance(values, list) or len(values) != len(MAX)
            or any(type(v) is not int or not 0 <= v <= m for v, m in zip(values, MAX))):
        raise ValueError("Expected six integer scores within " + str(MAX))
    return sum(values)


def evaluate(case):
    """Baseline is the actual target. A previous model output is a separate comparison."""
    if not isinstance(case, dict):
        raise ValueError("Expected a review object")
    base, candidate = case.get("baseline"), case.get("candidate")
    total = scores(candidate)
    blocks = []
    if base is None:
        blocks.append("baseline:unknown")
    else:
        scores(base)
        blocks += [axis + ":lower" for axis, a, b in zip(AXES, base, candidate) if b < a]
    checks = case.get("checks", {})
    if not isinstance(checks, dict) or set(checks) - set(CHECKS):
        raise ValueError("Unexpected review checks")
    for name in CHECKS:
        state = checks.get(name, "unknown")
        if state not in STATES:
            raise ValueError("Unexpected state for " + name)
        if state != "ok":
            blocks.append(name + ":" + state)
    if total < 90:
        blocks.append("score:below90")
    return {"score": total, "blocks": blocks, "result": "preview" if blocks else "pass"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        verdict = evaluate(json.loads(args.file.read_text(encoding="utf-8")))
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(verdict, ensure_ascii=False))
    return 1 if verdict["blocks"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
