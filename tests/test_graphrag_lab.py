"""Tests for graphrag_lab.py (the AI Dictionary: Markdown entries → graph.json). Run: python3 -m unittest discover tests"""
import json
import os
import re
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import graphrag_lab as g  # noqa: E402


class Corpus(unittest.TestCase):
    """Each test writes its own small corpus."""
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name
        self.dir = os.path.join(self.tmp, "corpus")
        os.mkdir(self.dir)

    def write(self, path, text):
        path = os.path.join(self.dir, path)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def terms(self):
        return {t["id"]: t for t in g.parse_folder(self.dir)[0]}

    def edges(self):
        return {(e["source"], e["target"]): e["via"] for e in g.build_edges(g.parse_folder(self.dir)[0])[0]}


class Parse(Corpus):
    def test_single_term_file(self):
        self.write("Context/Smart zone.md", '---\ndescription: "Early: the agent is sharp."\naliases:\n  - Dumb zone\n  - "Focus zone"\n---\n\nThe text.\n')
        self.assertEqual(self.terms()["smart-zone"], {
            "id": "smart-zone", "title": "Smart zone", "aliases": ["Dumb zone", "Focus zone"], "category": "Context", "status": "draft",
            "summary": "Early: the agent is sharp.", "body": "The text."})

    def test_frontmatter_wins_over_file_and_folder(self):
        self.write("Folder/file.md", "---\ntitle: Real title\ncategory: Real category\naliases: [A one, B two]\n---\n# Heading\nText.")
        t = self.terms()["real-title"]
        self.assertEqual((t["category"], t["aliases"], t["body"]), ("Real category", ["A one", "B two"], "Text."))

    def test_no_frontmatter(self):
        self.write("Token.md", "A token is a [small piece](https://example.com) of text. It is short.")
        t = self.terms()["token"]
        self.assertEqual((t["category"], t["summary"]), (g.NO_CATEGORY, "A token is a small piece of text."))

    def test_many_terms_in_one_file(self):
        self.write("all.md", "# Dictionary\nIntro.\n\n## The Model\n\n### Token\nA piece.\n\n```\n### not a term\n```\n\n### Model\nA program.\n\n## Failures\n### Bias\nA lean.\n")
        t = self.terms()
        self.assertEqual({k: v["category"] for k, v in t.items()}, {"token": "The Model", "model": "The Model", "bias": "Failures"})
        self.assertIn("### not a term", t["token"]["body"])
        self.assertEqual(t["model"]["body"], "A program.")

    def test_subheadings_stay_in_a_file_with_frontmatter(self):
        self.write("Token.md", "---\ndescription: A piece.\n---\nText.\n\n### Details\nMore.")
        self.assertEqual(list(self.terms()), ["token"])

    def test_problems_do_not_stop_the_build(self):
        self.write("a/Token.md", "First.")
        self.write("b/token.md", "Second.")
        self.write("Empty.md", "\n")
        self.write("notes.txt", "Not an entry.")
        terms, problems = g.parse_folder(self.dir)
        self.assertEqual([t["body"] for t in terms], ["First."])
        self.assertEqual(len(problems), 2)

    def test_symlink_out_of_the_folder_is_skipped(self):
        secret = os.path.join(self.tmp, "secret.md")
        with open(secret, "w") as f:
            f.write("Private.")
        os.symlink(secret, os.path.join(self.dir, "Secret.md"))
        terms, problems = g.parse_folder(self.dir)
        self.assertEqual((terms, len(problems)), ([], 1))


class Edges(Corpus):
    def test_links_in_each_form(self):
        self.write("Agent.md", "See [[Smart zone]], [[token|small pieces]], [the harness](./Harness.md) and [the budget](../x/Attention%20budget.md#top).")
        for name in ("Smart zone", "Token", "Harness", "Attention budget"):
            self.write(f"{name}.md", "Text.")
        self.assertEqual(self.edges(), {("agent", k): "link" for k in ("smart-zone", "token", "harness", "attention-budget")})

    def test_mentions_are_whole_words_and_longest_first(self):
        self.write("Context.md", "Text.")
        self.write("Context window.md", "Text.")
        self.write("Agent.md", "The Context\nWindows of two contextual systems.")
        self.assertEqual(self.edges(), {("agent", "context-window"): "mention"})

    def test_capitals_and_aliases(self):
        self.write("RAG.md", "---\naliases: [Retrieval-augmented generation]\n---\nText.")
        self.write("Cloth.md", "A rag cleans the desk.")
        self.write("Search.md", "It uses RAG.")
        self.write("Answer.md", "It uses retrieval-augmented generation.")
        self.assertEqual(self.edges(), {("search", "rag"): "mention", ("answer", "rag"): "mention"})

    def test_link_wins_over_mention_and_no_self_link(self):
        self.write("Token.md", "A token is not a [[Token]].")
        self.write("Model.md", "A token, then a [[token]].")
        self.assertEqual(self.edges(), {("model", "token"): "link"})

    def test_code_and_link_text_are_not_mentions(self):
        self.write("Token.md", "Text.")
        self.write("Model.md", "Text.")
        self.write("Agent.md", "`token`\n\n```\ntoken\n```\n\n[[Model|a token machine]]")
        self.assertEqual(self.edges(), {("agent", "model"): "link"})

    def test_broken_link_is_a_problem(self):
        self.write("Agent.md", "See [[Nothing]] and [a site](https://example.com/page.md).")
        edges, problems = g.build_edges(g.parse_folder(self.dir)[0])
        self.assertEqual((edges, len(problems)), ([], 1))


class Graph(Corpus):
    def make(self):
        self.write("Model.md", "It reads a [[token]].")
        self.write("Token.md", "A [[model]] reads it. Café.")
        self.write("Agent.md", "It uses a [[model]] and a token.")
        return g.build(self.dir, os.path.join(self.tmp, "out", "graph.json"))[0]

    def test_file_equals_the_graph(self):
        graph = self.make()
        with open(os.path.join(self.tmp, "out", "graph.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f), graph)
        self.assertEqual(g.validate_graph(graph), [])
        self.assertEqual({n["id"]: (n["in_degree"], n["out_degree"]) for n in graph["nodes"]},
                         {"agent": (0, 1), "model": (2, 1), "token": (1, 1)})

    def test_mentions_are_reported_and_not_in_the_graph(self):
        self.make()
        graph, _, mentions = g.build(self.dir, os.path.join(self.tmp, "graph.json"))
        self.assertEqual([(e["source"], e["target"]) for e in mentions], [("agent", "token")])
        self.assertEqual({e["via"] for e in graph["links"]}, {"link"})

    def test_validation_finds_each_fault(self):
        faults = [lambda x: x.update(version=99), lambda x: x["nodes"][0].pop("summary"),
                  lambda x: x["nodes"].append(x["nodes"][0]), lambda x: x["links"][0].update(target="missing"),
                  lambda x: x["links"].append(x["links"][0]), lambda x: x["nodes"][0].update(in_degree=9)]
        for i, fault in enumerate(faults):
            with self.subTest(i):
                graph = json.loads(json.dumps(self.make()))
                fault(graph)
                self.assertTrue(g.validate_graph(graph))

    def test_ready_leaves_the_drafts_out(self):
        self.write("Model.md", "---\nstatus: ready\n---\nIt reads a [[token]] for an [[agent]].")
        self.write("Token.md", "---\nstatus: Ready\n---\nText.")
        self.write("Agent.md", "---\nstatus: draft\n---\nIt uses a [[model]].")
        self.write("Tool.md", "---\nstatus: done\n---\nText.")
        graph, problems, _ = g.build(self.dir, os.path.join(self.tmp, "graph.json"), ready=True)
        self.assertEqual([n["id"] for n in graph["nodes"]], ["model", "token"])
        self.assertEqual([(e["source"], e["target"]) for e in graph["links"]], [("model", "token")])
        self.assertEqual(len(problems), 1)  # "done" is not a status

    def test_nothing_ready(self):
        self.write("Model.md", "Text.")
        with self.assertRaises(ValueError):
            g.build(self.dir, os.path.join(self.tmp, "graph.json"), ready=True)

    def test_the_server_builds_again_after_an_edit(self):
        out = os.path.join(self.tmp, "graph.json")
        self.write("Model.md", "Old.")
        self.write("Token.md", "Text.")
        body = lambda: [n["body"] for n in json.load(open(g.fresh_graph(out), encoding="utf-8"))["nodes"]]
        with mock.patch.multiple(g, CORPUS=self.dir, SOURCE_DIR=os.path.join(self.tmp, "none")):
            self.assertEqual(body(), ["Old.", "Text."])
            os.utime(out, (2e9, 2e9))  # newer than each entry: not built again
            self.write("Model.md", "New.")
            self.assertEqual(body(), ["Old.", "Text."])
            os.utime(out, (1, 1))
            os.remove(os.path.join(self.dir, "Token.md"))
            self.assertEqual(body(), ["New."])

    def test_empty_or_missing_folder(self):
        for folder in (self.dir, os.path.join(self.tmp, "none")):
            with self.assertRaises(ValueError):
                g.build(folder, os.path.join(self.tmp, "graph.json"))


class Curriculum(Corpus):
    def test_categories_and_planned_terms(self):
        self.write("list.txt", "## Section 1 — The Model\n\n- Token\n- Input tokens\n\n## Failure Modes\n\n- Hallucination\n")
        where = g.read_curriculum(os.path.join(self.dir, "list.txt"))
        self.assertEqual(where, {"token": "The Model", "input-tokens": "The Model", "hallucination": "Failure Modes"})
        self.write("Token.md", "See [[Hallucination]] and [[Nothing]].")
        edges, problems = g.build_edges(g.parse_folder(self.dir)[0], where)
        self.assertEqual((edges, len(problems)), ([], 1))


class Export(Corpus):
    def setUp(self):
        super().setUp()
        self.write("Model.md", "---\nstatus: ready\n---\nIt reads a [[token]].")
        self.write("Token.md", "Secret draft.")
        self.site = os.path.join(self.tmp, "site")

    def read(self, name):
        with open(os.path.join(self.site, name), encoding="utf-8") as f:
            return f.read()

    def test_the_site_is_complete_and_has_no_part_of_lm_trace(self):
        g.export(self.site, self.dir)
        page = self.read("index.html")
        for word in ("lm-trace", "LM Trace", "LM Studio", "sideToggle", "settings.html", "class=\"side\""):
            self.assertNotIn(word, page)
        self.assertEqual(page.count("<script"), page.count("</script>"))
        files = re.findall(r'(?:src|href)="([^"$?#]+)"|s\.src = "([^"]+)"|import\("\./([^"]+)"\)|fetch\("([^"]+)"', page)
        files = {next(filter(None, f)) for f in files}
        self.assertIn("graphrag-data/graph.json", files)
        self.assertIn("vendor/three.core.js", files)
        for f in files:
            self.assertFalse(f.startswith(("/", "http")), f)
            self.assertTrue(os.path.isfile(os.path.join(self.site, f)), f)
        self.assertTrue(os.path.isfile(os.path.join(self.site, "vendor", "LICENSE-d3.txt")))

    def test_drafts_only_when_asked(self):
        g.export(self.site, self.dir)
        self.assertNotIn("Secret draft", self.read("graphrag-data/graph.json"))
        g.export(self.site, self.dir, drafts=True)  # also: again into the same folder
        self.assertIn("Secret draft", self.read("graphrag-data/graph.json"))

    def test_another_folder_is_safe(self):
        os.mkdir(self.site)
        for name in ("notes.txt", "index.html"):
            with open(os.path.join(self.site, name), "w") as f:
                f.write("mine")
            with self.assertRaises(ValueError):
                g.export(self.site, self.dir)
            self.assertEqual(self.read(name), "mine")
        self.assertEqual(sorted(os.listdir(self.site)), ["index.html", "notes.txt"])

    def test_a_mark_without_a_partner(self):
        with self.assertRaises(ValueError):
            g.static_page("<!-- lm-trace:start --> a")


class StarterDictionary(unittest.TestCase):
    def test_no_problems_and_each_entry_is_connected(self):
        terms, problems = g.parse_folder(g.CORPUS)
        edges, more = g.build_edges(terms)
        self.assertEqual(problems + more, [])
        graph = g.to_graph(terms, edges)
        self.assertEqual(g.validate_graph(graph), [])
        for n in graph["nodes"]:
            with self.subTest(n["title"]):
                self.assertTrue(n["in_degree"] and n["out_degree"])
                self.assertNotEqual(n["category"], g.NO_CATEGORY)
                self.assertLessEqual(len(n["summary"]), 140)
                self.assertTrue(80 <= len(n["body"].split()) <= 160, len(n["body"].split()))


if __name__ == "__main__":
    unittest.main()
