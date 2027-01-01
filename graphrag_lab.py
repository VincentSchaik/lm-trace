"""The AI Dictionary page: Markdown entries → a graph of terms (graph.json) that the browser draws.

Each entry is a node. An edge says that the text of one entry refers to another entry: with a link that the author
wrote (via "link"), or because the text names the other term (via "mention"). graph.json has only the links: mentions
of general words such as "model" connect almost everything. No model and no vectors are used here.

Two file formats:
- one term per file: the file name is the title; optional frontmatter: title, description, aliases, category
- many terms per file: a "### Term" heading starts each term (a file with frontmatter is always one term)

    python3 graphrag_lab.py build [--corpus FOLDER]     writes graphrag-data/graph.json
    python3 graphrag_lab.py build --mentions            also lists the mentions: terms that an entry names but does not link
    python3 graphrag_lab.py build --ready               the same, with only the entries marked "status: ready"

    python3 graphrag_lab.py export FOLDER               writes the dictionary as a static site, with only the ready entries
    python3 graphrag_lab.py export FOLDER --drafts      the same, with the drafts too: for a look at it, not to publish

The default source is dictionary-source/ if it exists, else the sample entries in dictionary-corpus/.
dictionary-source/ is the work in progress, in its own private git repo, so it is in .gitignore here.
Each entry has a status in its frontmatter: draft (also when there is none) or ready.
"""
import argparse
import json
import os
import re
import shutil
import sys
import threading
import urllib.parse

ROOT = os.path.dirname(os.path.abspath(__file__))
CORPUS = os.path.join(ROOT, "dictionary-corpus")
SOURCE_DIR = os.path.join(ROOT, "dictionary-source")  # the work in progress; never in the git repo of LM Trace
CURRICULUM = "Curriculum.md"  # the checklist: "## Section" headings with "- Term" lines
GRAPH_FILE = os.path.join(ROOT, "graphrag-data", "graph.json")
VERSION = 1  # of the graph.json format
NO_CATEGORY = "Other"
MAX_BYTES = 200_000  # per file
STATUSES = ("draft", "ready")

FENCE = re.compile(r"^(```|~~~).*?^\1[^\n]*$", re.S | re.M)
CODE = re.compile(r"`[^`\n]+`")
WIKI = re.compile(r"\[\[([^\]|\n]+)(?:\|([^\]\n]+))?\]\]")
MDLINK = re.compile(r"(?<!!)\[([^\]\n]+)\]\(([^)\s]+)\)")


def slug(title):
    return "-".join(re.findall(r"[^\W_]+", title.lower()))


# ---- Parse: Markdown files → terms

def _unquote(v):
    v = v.strip()
    return v[1:-1] if len(v) > 1 and v[0] == v[-1] and v[0] in "\"'" else v


def frontmatter(text):
    """({key: text or list}, the rest). Only what the entries need: "key: value", "key: [a, b]" and "- item" lines."""
    m = re.match(r"---[ \t]*\n(.*?)^---[ \t]*(?:\n|\Z)", text, re.S | re.M)
    if not m:
        return {}, text
    meta, key = {}, None
    for line in m.group(1).splitlines():
        item = re.match(r"\s*-\s+(.+)", line)
        pair = re.match(r"([\w-]+):\s*(.*)", line)
        if item and key:
            if not isinstance(meta[key], list):
                meta[key] = []
            meta[key].append(_unquote(item.group(1)))
        elif pair:
            key, v = pair.group(1).lower(), pair.group(2).strip()
            meta[key] = [_unquote(x) for x in v[1:-1].split(",") if x.strip()] if v[:1] == "[" and v[-1:] == "]" else _unquote(v)
    return meta, text[m.end():]


def first_sentence(body):
    text = MDLINK.sub(r"\1", WIKI.sub(lambda m: m.group(2) or m.group(1), body)).strip()
    para = " ".join(text.split("\n\n")[0].split())
    return re.split(r"(?<=[.!?])\s", para, maxsplit=1)[0]


def _term(title, body, category, summary="", aliases=(), status="draft"):
    return {"id": slug(title), "title": title, "aliases": [a for a in aliases if a], "category": category or NO_CATEGORY,
            "status": status, "summary": summary or first_sentence(body), "body": body}


def _split(text, category):
    """The terms of a file with "### Term" headings. A "## Heading" sets the category of the terms below it."""
    hidden = FENCE.sub(lambda m: re.sub(r"[^\n]", " ", m.group()), text)  # same length: a "###" inside code is not a term
    heads = list(re.finditer(r"^(#{1,3})[ \t]+(.+?)[ \t#]*$", hidden, re.M))
    out = []
    for i, h in enumerate(heads):
        if h.group(1) == "##":
            category = h.group(2)
        elif h.group(1) == "###":
            end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
            out.append(_term(h.group(2), text[h.end():end].strip(), category))
    return out


def parse_file(path, category=""):
    with open(path, encoding="utf-8-sig") as f:
        text = f.read()
    meta, body = frontmatter(text)
    if not meta:
        terms = _split(text, category)
        if terms:
            return terms
    aliases = meta.get("aliases") or []
    title = meta.get("title") or os.path.splitext(os.path.basename(path))[0]
    body = re.sub(r"\A\s*# [^\n]*\n", "", body).strip()  # the title is not part of the text
    return [_term(title, body, meta.get("category") or category, meta.get("description", ""),
                  aliases if isinstance(aliases, list) else [aliases], str(meta.get("status") or "draft").lower())]


def parse_folder(folder):
    """(terms, problems). A problem is a sentence for the author; it never stops the build."""
    root = os.path.realpath(folder)
    terms, problems, seen = [], [], {}
    for here, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        for name in sorted(files):
            path = os.path.join(here, name)
            rel = os.path.relpath(path, root)
            if name.startswith(".") or not name.lower().endswith(".md"):
                continue
            if not os.path.realpath(path).startswith(root + os.sep):
                problems.append(f"{rel}: skipped, the link goes out of the folder")
                continue
            try:
                if os.path.getsize(path) > MAX_BYTES:
                    problems.append(f"{rel}: skipped, larger than {MAX_BYTES:,} bytes")
                    continue
                found = parse_file(path, "" if here == root else os.path.basename(here))
            except (OSError, UnicodeDecodeError) as e:
                problems.append(f"{rel}: cannot be read ({e})")
                continue
            for t in found:
                if not t["body"] or not t["id"]:
                    problems.append(f"{rel}: \"{t['title']}\" has no text")
                elif t["id"] in seen:
                    problems.append(f"{rel}: \"{t['title']}\" is already in {seen[t['id']]}")
                else:
                    if t["status"] not in STATUSES:
                        problems.append(f"{rel}: the status \"{t['status']}\" is not draft or ready, so it counts as draft")
                        t["status"] = "draft"
                    seen[t["id"]] = rel
                    terms.append(t)
    return terms, problems


# ---- The curriculum: the checklist of terms, by category

def read_curriculum(path):
    """{term id: category}. "## Section 4 — Failure Modes" gives the category "Failure Modes"."""
    with open(path, encoding="utf-8-sig") as f:
        text = f.read()
    section, where = "", {}
    for line in text.splitlines():
        head, item = re.match(r"##\s+(.+)", line), re.match(r"-\s+(.+)", line)
        if head:
            section = re.sub(r"^Section \d+\s*[—–-]\s*", "", head.group(1).strip())
        elif item and section:
            where[slug(item.group(1))] = section
    return where


# ---- Edges: which entry refers to which

def name_index(terms):
    """{slug of a title or an alias: term id}. A title wins over an alias; the first alias wins over a later one."""
    names = {t["id"]: t["id"] for t in terms}
    for t in terms:
        for a in t["aliases"]:
            names.setdefault(slug(a), t["id"])
    return names


def link_target(href):
    """The term name in a Markdown link to an entry: "./Smart%20zone.md#top" → "Smart zone". None: not an entry."""
    u = urllib.parse.urlparse(href)
    path = urllib.parse.unquote(u.path)
    if u.scheme or u.netloc or not path.lower().endswith(".md"):
        return None
    return os.path.basename(path)[:-3]


def _pattern(names):
    """One regex for all names, the longest first, so that "context window" does not also count as "context".
    A plural s is allowed. A name in capitals (AI, RAG) must be in capitals in the text."""
    def one(n):
        words = r"\s+".join(re.escape(w) for w in n.split())
        return f"{words}s?" if n.isupper() else f"(?i:{words}s?)"
    return re.compile(r"(?<!\w)(?:" + "|".join(f"({one(n)})" for n in names) + r")(?!\w)")


def build_edges(terms, planned=()):
    """(edges, problems). One edge per source and target; a link wins over a mention.
    planned: ids of terms on the checklist. A link to one that has no entry yet is not a problem."""
    names, problems, edges = name_index(terms), [], []
    said = sorted({(n, names[slug(n)]) for t in terms for n in [t["title"], *t["aliases"]] if slug(n)},
                  key=lambda x: (-len(x[0]), x[0]))
    pattern = _pattern([n for n, _ in said]) if said else None
    for t in terms:
        found = {}
        text = CODE.sub(" ", FENCE.sub(" ", t["body"]))

        def link(name):
            target = names.get(slug(name))
            if target is None:
                if slug(name) not in planned:
                    problems.append(f"{t['title']}: the link to \"{name.strip()}\" has no entry")
            elif target != t["id"]:
                found[target] = "link"

        def wiki(m):
            link(m.group(1))
            return " \0 "  # a break: the words around a link do not join into a name

        def markdown(m):
            name = link_target(m.group(2))
            if name is None:
                return m.group(1)  # a web link: its text can name a term
            link(name)
            return " \0 "

        text = MDLINK.sub(markdown, WIKI.sub(wiki, text))
        for m in pattern.finditer(text) if pattern else ():
            target = said[m.lastindex - 1][1]
            if target != t["id"]:
                found.setdefault(target, "mention")
        edges += [{"source": t["id"], "target": k, "type": "REFERENCES", "via": via} for k, via in found.items()]
    return edges, problems


# ---- graph.json

def to_graph(terms, edges):
    nodes = [{**t, "in_degree": sum(e["target"] == t["id"] for e in edges),
              "out_degree": sum(e["source"] == t["id"] for e in edges)} for t in terms]
    return {"version": VERSION, "nodes": nodes, "links": edges}


def validate_graph(g):
    """The errors in a graph; [] when it is correct. The page and Milestone 2 depend on this format."""
    if not isinstance(g, dict) or g.get("version") != VERSION or not isinstance(g.get("nodes"), list) or not isinstance(g.get("links"), list):
        return [f"expected an object with version {VERSION}, nodes and links"]
    errors, ids, pairs = [], set(), set()
    fields = {"id": str, "title": str, "aliases": list, "category": str, "status": str, "summary": str, "body": str, "in_degree": int, "out_degree": int}
    for i, n in enumerate(g["nodes"]):
        bad = [k for k, kind in fields.items() if not isinstance(n.get(k), kind)] if isinstance(n, dict) else list(fields)
        if bad:
            errors.append(f"node {i}: missing or wrong: {', '.join(bad)}")
        elif n["id"] in ids:
            errors.append(f"node {i}: the id {n['id']} is used twice")
        else:
            ids.add(n["id"])
    for i, e in enumerate(g["links"]):
        if not isinstance(e, dict) or not all(isinstance(e.get(k), str) for k in ("source", "target", "type", "via")):
            errors.append(f"link {i}: expected source, target, type and via")
            continue
        pair = (e["source"], e["target"])
        if not ids.issuperset(pair):
            errors.append(f"link {i}: {pair[0]} → {pair[1]} has an end that is not a node")
        if pair[0] == pair[1] or pair in pairs:
            errors.append(f"link {i}: {pair[0]} → {pair[1]} is a self-link or a duplicate")
        pairs.add(pair)
    if not errors:
        for n in g["nodes"]:
            if (n["in_degree"], n["out_degree"]) != (sum(b == n["id"] for _, b in pairs), sum(a == n["id"] for a, _ in pairs)):
                errors.append(f"{n['id']}: the degrees do not match the links")
    return errors


def build(corpus=None, out=GRAPH_FILE, ready=False):
    """Read the corpus and write graph.json. Returns (graph, problems, mentions).
    ready: only the entries marked ready, and the edges between them."""
    where = {}
    if corpus is None:
        corpus = CORPUS
        if os.path.isfile(os.path.join(SOURCE_DIR, CURRICULUM)):
            corpus, where = os.path.join(SOURCE_DIR, "dictionary"), read_curriculum(os.path.join(SOURCE_DIR, CURRICULUM))
    if not os.path.isdir(corpus):
        raise ValueError(f"There is no folder {corpus}")
    terms, problems = parse_folder(corpus)
    if not terms:
        raise ValueError(f"No entries found in {corpus}")
    if where:
        problems += [f"{t['title']}: not in {CURRICULUM}, so it has no category" for t in terms if t["id"] not in where]
        for t in terms:
            t["category"] = where.get(t["id"], t["category"])
        order = list(where)  # the legend shows the categories in the order of the curriculum
        terms.sort(key=lambda t: order.index(t["id"]) if t["id"] in where else len(order))
        todo = len(where.keys() - {t["id"] for t in terms})
        if todo:
            problems.append(f"{todo} terms in {CURRICULUM} have no entry yet")
    edges, more = build_edges(terms, where)
    if ready:
        terms = [t for t in terms if t["status"] == "ready"]
        if not terms:
            raise ValueError("No entry has \"status: ready\" yet")
        ids = {t["id"] for t in terms}
        edges = [e for e in edges if e["source"] in ids and e["target"] in ids]
    mentions = [e for e in edges if e["via"] == "mention"]
    graph = to_graph(terms, [e for e in edges if e["via"] == "link"])
    errors = validate_graph(graph)
    if errors:
        raise ValueError("graph.json is not valid: " + "; ".join(errors))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out + ".tmp", "w", encoding="utf-8") as f:
        json.dump(graph, f, ensure_ascii=False, indent=1)
    os.replace(out + ".tmp", out)  # atomic: never a half-written file
    return graph, problems + more, mentions


PAGE_TITLE = "<title>AI Dictionary</title>"


def static_page(html):
    """The page without the parts that need LM Trace: what is between the lm-trace marks."""
    html, n = re.subn(r"[ \t]*(<!--|/\*) lm-trace:start (?:-->|\*/).*?\1 lm-trace:end (?:-->|\*/)\n?", "", html, flags=re.S)
    if not n or "lm-trace:" in html:
        raise ValueError("dictionary.html: an lm-trace mark has no partner")
    return html


def export(folder, corpus=None, drafts=False):
    """Write the dictionary as a static site: any web server can serve the folder. Returns the same as build().
    It replaces the files of an earlier export, and leaves all other files in the folder as they are."""
    index = os.path.join(folder, "index.html")
    if os.path.exists(index):
        with open(index, encoding="utf-8", errors="replace") as f:
            if PAGE_TITLE not in f.read():
                raise ValueError(f"{index} is another page. Use an empty folder.")
    elif os.path.isdir(folder) and any(not n.startswith(".") for n in os.listdir(folder)):
        raise ValueError(f"{folder} has other files. Use an empty folder.")
    with open(os.path.join(ROOT, "dictionary.html"), encoding="utf-8") as f:
        page = static_page(f.read())
    result = build(corpus, os.path.join(folder, "graphrag-data", "graph.json"), ready=not drafts)
    for name in ("theme.css", "dictionary.js"):
        shutil.copyfile(os.path.join(ROOT, name), os.path.join(folder, name))
    shutil.copytree(os.path.join(ROOT, "vendor"), os.path.join(folder, "vendor"), dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns(".*", "README.md"))
    with open(index, "w", encoding="utf-8") as f:
        f.write(page)
    return result


_lock = threading.Lock()


def fresh_graph(out=GRAPH_FILE):
    """The path of graph.json, built again when an entry is newer (for the server: an edit shows after a reload)."""
    with _lock:
        folder = SOURCE_DIR if os.path.isfile(os.path.join(SOURCE_DIR, CURRICULUM)) else CORPUS
        files = [os.path.abspath(__file__)]
        for here, dirs, names in os.walk(folder):
            dirs[:] = [d for d in dirs if not d.startswith(".")]
            files += [here] + [os.path.join(here, n) for n in names if n.endswith(".md")]  # a folder changes when a file goes
        if not os.path.exists(out) or os.path.getmtime(out) < max(map(os.path.getmtime, files)):
            build(out=out)
        return out


def main(argv=None):
    p = argparse.ArgumentParser(description="Build the graph of the AI Dictionary.")
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="write graphrag-data/graph.json")
    b.add_argument("--corpus", help="a folder with Markdown entries, in place of the default source")
    b.add_argument("--mentions", action="store_true", help="list the terms that an entry names but does not link")
    b.add_argument("--ready", action="store_true", help="only the entries marked ready")
    x = sub.add_parser("export", help="write the dictionary as a static site")
    x.add_argument("folder", help="an empty folder, or the folder of an earlier export")
    x.add_argument("--corpus", help="a folder with Markdown entries, in place of the default source")
    x.add_argument("--drafts", action="store_true", help="the drafts too: for a look at it, not to publish")
    a = p.parse_args(argv)
    try:
        if a.cmd == "export":
            graph, problems, mentions = export(a.folder, a.corpus, a.drafts)
        else:
            graph, problems, mentions = build(a.corpus, ready=a.ready)
    except (ValueError, OSError) as e:
        print(e, file=sys.stderr)
        return 1
    print(f"{len(graph['nodes'])} terms ({sum(n['status'] == 'ready' for n in graph['nodes'])} ready), {len(graph['links'])} links, {len(mentions)} mentions not linked")
    if a.cmd == "build" and a.mentions:
        for e in mentions:
            print(f"Mention: {e['source']} → {e['target']}")
    for x in problems:
        print("Problem:", x)
    print(GRAPH_FILE if a.cmd == "build" else os.path.abspath(a.folder))
    return 0


if __name__ == "__main__":
    sys.exit(main())
