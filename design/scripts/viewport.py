"""Check user-supplied pixel rectangles for clipping and UI overlap. No image I/O."""
import argparse
import json
from pathlib import Path

if __package__:
    from .review import load_record
else:
    from review import load_record


def pixels(value, count):
    return isinstance(value, list) and len(value) == count and all(type(n) is int for n in value)


def inside(inner, outer):
    left, top, right, bottom = inner
    return outer[0] <= left < right <= outer[2] and outer[1] <= top < bottom <= outer[3]


def overlaps(a, b):
    return max(a[0], b[0]) < min(a[2], b[2]) and max(a[1], b[1]) < min(a[3], b[3])


def inspect_view(view):
    if not isinstance(view, dict) or set(view) != {"canvas", "visible", "overlays", "regions"}:
        raise ValueError("Expected canvas, visible, overlays and regions")
    size, visible = view["canvas"], view["visible"]
    if not pixels(size, 2) or min(size) <= 0:
        raise ValueError("Expected positive integer canvas width and height")
    canvas = [0, 0, *size]
    if not pixels(visible, 4) or not inside(visible, canvas):
        raise ValueError("Invalid visible rectangle")
    if not view["regions"]:
        raise ValueError("Expected at least one region")
    for group, bounds in (("regions", canvas), ("overlays", visible)):
        if not isinstance(view[group], dict):
            raise ValueError("Expected named rectangles for " + group)
        for name, rect in view[group].items():
            if (not isinstance(name, str) or not name.strip() or not pixels(rect, 4)
                    or not inside(rect, bounds)):
                raise ValueError("Invalid rectangle in " + group)
    clipped = [name for name, rect in view["regions"].items() if not inside(rect, visible)]
    covered = {name: [ui for ui, area in view["overlays"].items() if overlaps(rect, area)]
               for name, rect in view["regions"].items()}
    return {"clipped": clipped, "covered": {k: v for k, v in covered.items() if v}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        result = inspect_view(load_record(args.file))
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False))
    return 1 if any(result.values()) else 0


if __name__ == "__main__":
    raise SystemExit(main())
