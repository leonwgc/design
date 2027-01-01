"""Compare recorded product-page observations. Does not fetch, read images or run ads."""
import argparse
from collections import Counter
import json
from math import gcd
from fractions import Fraction
from pathlib import Path
import re
from unicodedata import normalize

if __package__:
    from .review import load_record
else:
    from review import load_record

SCOPE = ("category", "slot", "ratio", "phase", "band")
OBSERVATIONS = ("focus", "backdrop", "proof")
FIXED = ("sku", "slot", "ratio", "price", "offer", "copy")
CREATIVE = ("scale", "position", "angle", "background", "props", "lighting", "typography")


def value(field, item):
    if item is None:
        return None
    if not isinstance(item, str):
        raise ValueError("Use text or null for " + field)
    text = item.strip()
    if text.casefold() in ("", "unknown", "未知", "待核", "?"):
        return None
    if field == "ratio":
        match = re.fullmatch(r"([1-9][0-9]*)\s*[:x×]\s*([1-9][0-9]*)", normalize("NFKC", text))
        if not match:
            raise ValueError("Expected ratio like 3:4 or 750x1000")
        width, height = map(int, match.groups())
        factor = gcd(width, height)
        return f"{width // factor}:{height // factor}"
    if field in ("scale", "angle", "position"):
        def number(match):
            return match[0].rstrip("0").rstrip(".")
        return re.sub(r"(?<![0-9.])[0-9]+[.][0-9]+(?=%|°|px|度|％)", number, text)
    return text


def observation(row, fields):
    if not isinstance(row, dict) or set(row) - {*fields, "source"}:
        raise ValueError("Unexpected sample fields")
    source = value("source", row.get("source"))
    if not source:
        raise ValueError("Every sample needs a source")
    return source, {k: value(k, row.get(k)) for k in fields}


def peers(data, tolerance=0.001):
    if type(tolerance) not in (float, int) or not 0 <= tolerance <= 0.01:
        raise ValueError("Relative peer tolerance must be in [0, 0.01]")
    near = []
    if not isinstance(data, dict) or set(data) != {"own", "peers"} or not isinstance(data["peers"], list):
        raise ValueError("Expected own and a list of peers")
    fields = SCOPE + OBSERVATIONS
    source, own = observation(data["own"], fields)
    seen, included, excluded = {source}, [], []
    counts = {k: Counter() for k in OBSERVATIONS}
    missing = []
    for row in data["peers"]:
        ref, item = observation(row, fields)
        if ref in seen:
            raise ValueError("Repeated sample source: " + ref)
        seen.add(ref)
        reasons = [k for k in SCOPE if own[k] is None or own[k] != item[k]]
        if reasons == ["ratio"] and own["ratio"] and item["ratio"]:
            target = Fraction(own["ratio"].replace(":", "/"))
            delta = abs(Fraction(item["ratio"].replace(":", "/")) / target - 1)
            if delta <= Fraction(str(tolerance)):
                near.append({"source": ref, "ratio": item["ratio"], "relative_error": float(delta)})
                reasons.clear()
        if reasons:
            excluded.append({"source": ref, "scope": reasons})
            continue
        included.append(ref)
        for field in OBSERVATIONS:
            if item[field] is None:
                missing.append({"source": ref, "field": field})
            else:
                counts[field][item[field]] += 1
    own_missing = [k for k in fields if own[k] is None]
    return {"near": near, "tolerance": tolerance, "included": included, "excluded": excluded, "counts": counts,
            "own": {k: own[k] for k in OBSERVATIONS}, "own_missing": own_missing,
            "missing": missing, "result": "observed" if included and not (missing or own_missing)
            else "incomplete"}


def ab(data):
    if not isinstance(data, dict) or set(data) != {"variable", "planned", "A", "B"}:
        raise ValueError("Expected variable, planned values and observations A, B")
    variable = data["variable"]
    if variable not in CREATIVE:
        raise ValueError("Select one creative field from " + ", ".join(CREATIVE))
    planned = data["planned"]
    if not isinstance(planned, dict) or set(planned) != {"A", "B"}:
        raise ValueError("Expected planned values for A and B")
    targets = {k: value(variable, v) for k, v in planned.items()}
    if None in targets.values() or targets["A"] == targets["B"]:
        raise ValueError("Expected distinct planned values")
    fields = FIXED + CREATIVE
    ref_a, a = observation(data["A"], fields)
    ref_b, b = observation(data["B"], fields)
    if ref_a == ref_b:
        raise ValueError("Use distinct A and B sources")
    missing = [k for k in fields if a[k] is None or b[k] is None]
    changes = [k for k in fields if k not in missing and a[k] != b[k]]
    extra = [k for k in changes if k != variable]
    off_plan = [k for k, item in (("A", a), ("B", b))
                if item[variable] is not None and item[variable] != targets[k]]
    changed = "unknown" if variable in missing else ("ok" if variable in changes else "wrong")
    controls = "wrong" if extra else ("unknown" if set(missing) - {variable} else "ok")
    checks = {"one_change": "wrong" if extra or off_plan else changed, "controls": controls}
    return {"changed": changes, "unplanned": extra, "off_plan": off_plan,
            "missing": missing, "checks": checks,
            "result": "comparable" if set(checks.values()) == {"ok"} else "incomplete"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("peers", "ab"))
    parser.add_argument("file", type=Path)
    parser.add_argument("--tolerance", type=float, help="relative ratio error, peers only")
    args = parser.parse_args()
    try:
        data = load_record(args.file)
        if args.mode == "peers":
            result = peers(data) if args.tolerance is None else peers(data, args.tolerance)
        elif args.tolerance is not None:
            raise ValueError("A/B requires an exact ratio")
        else:
            result = ab(data)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(result["result"] == "incomplete")


if __name__ == "__main__":
    raise SystemExit(main())
