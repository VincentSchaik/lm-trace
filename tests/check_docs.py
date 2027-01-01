"""Check the Markdown documents: every relative link and image must point to a file that exists,
and every #anchor to a heading of the target file. Uses only the standard library.

    python3 tests/check_docs.py
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LINK = re.compile(r"\]\(([^)\s]+)\)")
FENCE = re.compile(r"^```.*?^```", re.M | re.S)


def slug(heading):
    """The anchor that GitHub makes for a heading."""
    s = re.sub(r"[`*_\[\]()]", "", heading.strip().lower())
    s = re.sub(r"[^\w\- ]", "", s)
    return s.replace(" ", "-")


def anchors(path):
    text = FENCE.sub("", open(path, encoding="utf-8").read())
    return {slug(m.group(1)) for m in re.finditer(r"^#{1,6}\s+(.+)$", text, re.M)}


def documents():
    found = glob.glob(os.path.join(ROOT, "*.md")) + glob.glob(os.path.join(ROOT, "docs", "**", "*.md"), recursive=True)
    return sorted(found)


def check():
    errors = []
    for doc in documents():
        text = FENCE.sub("", open(doc, encoding="utf-8").read())
        for target in LINK.findall(text):
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            rel, _, frag = target.partition("#")
            path = doc if not rel else os.path.normpath(os.path.join(os.path.dirname(doc), rel))
            where = os.path.relpath(doc, ROOT)
            if not os.path.exists(path):
                errors.append(f"{where}: missing file {target}")
            elif frag and path.endswith(".md") and frag not in anchors(path):
                errors.append(f"{where}: missing anchor {target}")
    return errors


if __name__ == "__main__":
    problems = check()
    for p in problems:
        print(p)
    print(f"{len(problems)} problem(s) in {len(documents())} documents")
    sys.exit(1 if problems else 0)
