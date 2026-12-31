// Tests for dictionary.js: the text of the AI Dictionary page. Run: node --test tests/
const test = require("node:test");
const assert = require("node:assert/strict");
const { slug, nameIndex, render, find } = require("../dictionary.js");

const nodes = [
  { id: "model", title: "Model", aliases: ["LLM", "Token"] },
  { id: "token", title: "Token", aliases: [] },
  { id: "input-tokens", title: "Input tokens", aliases: ["Prompt tokens"] },
];
const names = nameIndex(nodes);
const link = (id, text) => `<a href="?term=${id}" data-term="${id}">${text}</a>`;

test("slug: the same as in graphrag_lab.py", () => {
  assert.equal(slug("Human-in-the-loop"), "human-in-the-loop");
  assert.equal(slug("  Café & Co_2 "), "café-co-2");
});
test("a title wins over an alias", () => assert.equal(names.get("token"), "token"));

test("links to terms", () => {
  assert.equal(render("A [[token]] and [[Input tokens|the text]].", names), `<p>A ${link("token", "token")} and ${link("input-tokens", "the text")}.</p>`);
  assert.equal(render("See [it](./Input%20tokens.md#top) or [[LLM]].", names), `<p>See ${link("input-tokens", "it")} or ${link("model", "LLM")}.</p>`);
  assert.equal(render("A [[draft term|draft]].", names), "<p>A draft.</p>");
});
test("paragraphs, lists and emphasis", () => {
  assert.equal(render("One\ntwo.\n\n*At work:* **ask**.\n\n- a\n- `b*c*`", names), "<p>One two.</p><p><em>At work:</em> <b>ask</b>.</p><ul><li>a</li><li><code>b*c*</code></li></ul>");
  assert.equal(render("snake_case_name and 2 * 3 * 4", names), "<p>snake_case_name and 2 * 3 * 4</p>");
});
test("no HTML or script from an entry", () => {
  assert.equal(render("<img src=x onerror=alert(1)>", names), "<p>&lt;img src=x onerror=alert(1)&gt;</p>");
  assert.equal(render("[x](javascript:alert)", names), "<p>x</p>");
  assert.ok(!render('[x](https://a.b/"onclick="alert)', names).includes('"onclick'));
  assert.ok(!render("[[token|<b onclick=x>]]", names).includes("<b"));
});
test("find: titles before aliases, and all terms without text", () => {
  const ids = q => find(nodes, q).map(n => n.id);
  assert.deepEqual(ids("tok"), ["token", "input-tokens", "model"]);
  assert.deepEqual(ids("llm"), ["model"]);
  assert.deepEqual(ids(" "), ["input-tokens", "model", "token"]);
  assert.deepEqual(ids("zzz"), []);
});
