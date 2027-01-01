"""Reconcile a SKU / shot plan. Only --root reads local output files."""
import argparse
from copy import deepcopy
import hashlib
import json
import posixpath
import unicodedata
from pathlib import Path, PureWindowsPath

if __package__:
    from . import pixels, review
else:
    import pixels, review


def label(value):
    if not isinstance(value, str) or not value or value.strip() != value:
        raise ValueError("Expected a nonempty label without outer whitespace")
    return value


def expected(plan):
    products, shots = plan.get("products"), plan.get("shots")
    if not isinstance(products, dict) or not products or not isinstance(shots, dict) or not shots:
        raise ValueError("Expected nonempty products and shots")
    for sku, source in products.items():
        label(sku)
        label(source)
    pairs = {}
    used = set()
    for shot, spec in shots.items():
        label(shot)
        if not isinstance(spec, dict) or set(spec) - {"tasks", "skus"}:
            raise ValueError("Expected tasks and optional skus per shot")
        tasks = spec.get("tasks")
        review.required_checks(tasks)
        tasks = tasks if "series" in tasks else [*tasks, "series"]
        skus = spec.get("skus", list(products))
        if not isinstance(skus, list) or not skus:
            raise ValueError("Expected nonempty skus")
        for sku in skus:
            if label(sku) not in products or (sku, shot) in pairs:
                raise ValueError("Unknown or repeated SKU for " + shot)
            used.add(sku)
            pairs[sku, shot] = tasks
    if used != set(products):
        raise ValueError("Some products have no planned shots")
    return pairs


def make_record(plan):
    if not isinstance(plan, dict) or set(plan) != {"products", "shots"}:
        raise ValueError("Expected a new plan with products and shots only")
    outputs = [
        {"sku": sku, "shot": shot, "source": "",
         "file": "", "review": review.template(tasks)}
        for (sku, shot), tasks in expected(plan).items()
    ]
    return {**deepcopy(plan), "outputs": outputs}


def fingerprint(root, name):
    """Inspect regular deliverables under the supplied folder, never following links."""
    parts = name.replace("\\", "/").split("/")
    if (PureWindowsPath(name).drive or any(
            p in ("", ".", "..") or ":" in p or "\x00" in p for p in parts)):
        return None, "file:outside"
    path = root
    try:
        for part in parts:
            path = path / part
            if path.is_symlink():
                return None, "file:link"
        if not path.resolve().is_relative_to(root):
            return None, "file:outside"
        if not path.is_file():
            return None, "file:missing"
        data = pixels.read_bytes(path)
        if not data:
            return None, "file:empty"
        pixels.inspect_file(data)
        return hashlib.sha256(data).hexdigest(), None
    except ValueError:
        return None, "file:format"
    except (OSError, RuntimeError):
        return None, "file:unreadable"


def evaluate_batch(record, plan=None, root=None):
    if (not isinstance(record, dict) or set(record) != {"products", "shots", "outputs"}
            or not isinstance(record["outputs"], list)):
        raise ValueError("Expected products, shots and an outputs list")
    if plan is not None and plan != {k: record[k] for k in ("products", "shots")}:
        raise ValueError("The recorded products or shots differ from the original plan")
    pairs = expected(record)
    if root is not None:
        root = Path(root)
        if root.is_symlink() or not root.is_dir():
            raise ValueError("Expected an existing output directory, not a link")
        root = root.resolve()
    fingerprints = {}
    seen, paths, blocks = set(), {}, {}

    def block(key, reason):
        blocks.setdefault(key, []).append(reason)

    for row in record["outputs"]:
        if not isinstance(row, dict) or set(row) != {"sku", "shot", "source", "file", "review"}:
            raise ValueError("Expected sku, shot, source, file and review per output")
        key = (label(row["sku"]), label(row["shot"]))
        if key not in pairs:
            block(key, "unplanned")
            continue
        if key in seen:
            block(key, "duplicate")
        seen.add(key)
        if not row["source"]:
            block(key, "source:unknown")
        elif row["source"] != record["products"][key[0]]:
            block(key, "source:mismatch")
        if row["file"] == "":
            block(key, "file:missing")
            continue
        path = posixpath.normpath(label(row["file"]).replace("\\", "/"))
        path = unicodedata.normalize("NFC", path).casefold()
        if path in paths:
            block(paths[path], "file:reused")
            block(key, "file:reused")
        if root is not None:
            digest, problem = fingerprint(root, row["file"])
            if problem:
                block(key, problem)
            elif digest in fingerprints:
                block(fingerprints[digest], "file:identical")
                block(key, "file:identical")
            else:
                fingerprints[digest] = key
        paths[path] = key
        case = row["review"]
        if not isinstance(case, dict):
            raise ValueError("Expected a review object")
        verdict = review.evaluate(case)
        if set(case.get("tasks", [])) != set(pairs[key]):
            block(key, "tasks:mismatch")
        for reason in verdict["blocks"]:
            block(key, reason)
    for key in pairs:
        if key not in seen:
            block(key, "missing")
    issues = [{"sku": sku, "shot": shot, "blocks": list(dict.fromkeys(reasons))}
              for (sku, shot), reasons in blocks.items()]
    result = {"expected": len(pairs), "recorded": len(record["outputs"]),
              "matched": len(seen - blocks.keys()), "issues": issues,
              "result": "preview" if issues else "consistent"}
    if root is not None:
        result["distinct_files"] = len(fingerprints)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--template", action="store_true", help="expand a plan with blank reviews")
    group.add_argument("--plan", type=Path, help="check scope against the original plan")
    parser.add_argument("--root", type=Path, help="verify listed image files under this directory")
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    if args.template and args.root:
        parser.error("--root requires a completed record")
    try:
        data = review.load_record(args.file)
        if args.template:
            result = make_record(data)
        elif args.plan:
            plan = review.load_record(args.plan)
            if not isinstance(plan, dict):
                raise ValueError("Expected a plan object")
            result = evaluate_batch(data, plan, args.root)
        else:
            result = evaluate_batch(data, root=args.root)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result.get("issues") else 0


if __name__ == "__main__":
    raise SystemExit(main())
