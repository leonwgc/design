"""Check portability and local references without network or generation."""
import re
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "ecommerce-image"


def check(root=ROOT):
    folder = root / SKILL.name
    entry = folder / "SKILL.md"
    interface = (folder / "agents/openai.yaml").read_text()
    errors = []
    if not re.search(r"^name: ecommerce-image$", entry.read_text(), re.M):
        errors.append("Unexpected skill name")
    if "default_prompt:" not in interface or "$ecommerce-image" not in interface:
        errors.append("Invalid invocation")
    docs = list(root.rglob("*.md"))
    edges = {}
    for doc in docs:
        edges[doc] = set()
        for href in re.findall(r'\]\(([^)]+)\)', doc.read_text()):
            if href.startswith("https://"):
                continue
            path = unquote(href.split("#")[0])
            target = (doc.parent / path).resolve()
            bound = folder if folder in doc.parents else root
            if not target.is_relative_to(bound) or not target.is_file():
                errors.append(f"{doc.name}: invalid local reference {href}")
            edges[doc].add(target)
    reached, todo = set(), [entry]
    while todo:
        current = todo.pop()
        if current not in reached:
            reached.add(current)
            todo.extend(edges.get(current, ()))
    for ref in (folder / "references").glob("*.md"):
        if ref not in reached:
            errors.append(f"Unreachable reference {ref.name}")
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"OK: {len(docs)} Markdown files, {len(reached) - 1} reachable resources")


if __name__ == "__main__":
    check()
