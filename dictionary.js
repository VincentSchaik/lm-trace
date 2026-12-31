// The text of the AI Dictionary page: finds the term that a link names, turns the Markdown of an entry into safe HTML,
// and searches the terms. No network and no page code, so node can test it.
(root => {
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  // The same rule as slug() in graphrag_lab.py.
  const slug = t => (String(t).toLowerCase().match(/[\p{L}\p{N}]+/gu) || []).join("-");
  // { slug of a title or an alias: term id }. A title wins over an alias, as in graphrag_lab.py.
  function nameIndex(nodes) {
    const names = new Map(nodes.map(n => [n.id, n.id]));
    for (const n of nodes) for (const a of n.aliases) if (!names.has(slug(a))) names.set(slug(a), n.id);
    return names;
  }
  const termLink = (id, html) => `<a href="?term=${encodeURIComponent(id)}" data-term="${esc(id)}">${html}</a>`;

  // One line of text. Everything is escaped first; a link that names no term stays plain text.
  function inline(text, names) {
    const keep = [], hold = html => `\0${keep.push(html) - 1}\0`;
    const term = (name, label) => { const id = names.get(slug(name)); return hold(id ? termLink(id, esc(label)) : esc(label)); };
    const t = String(text).replace(/\0/g, "")
      .replace(/`([^`\n]+)`/g, (_, c) => hold(`<code>${esc(c)}</code>`))
      .replace(/\[\[([^\]|\n]+)(?:\|([^\]\n]+))?\]\]/g, (_, name, label) => term(name, label || name))
      .replace(/\[([^\]\n]+)\]\(([^)\s]+)\)/g, (_, label, href) => {
        if (/^https?:\/\//i.test(href)) return hold(`<a href="${esc(href)}" target="_blank" rel="noopener noreferrer">${esc(label)}</a>`);
        let path = href.split(/[?#]/)[0];
        try { path = decodeURIComponent(path); } catch {}
        return /\.md$/i.test(path) ? term(path.split("/").pop().slice(0, -3), label) : hold(esc(label));
      });
    return esc(t).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/(^|[^\w*])[*_](?=\S)(.+?)[*_](?!\w)/g, "$1<em>$2</em>")
      .replace(/\0(\d+)\0/g, (_, i) => keep[+i]);
  }
  // Paragraphs, headings and simple lists: what the entries use.
  function render(body, names) {
    return String(body).split(/\n{2,}/).map(p => p.trim()).filter(Boolean).map(p => {
      const lines = p.split("\n");
      if (lines.every(l => /^\s*[-*] /.test(l))) return `<ul>${lines.map(l => `<li>${inline(l.replace(/^\s*[-*] /, ""), names)}</li>`).join("")}</ul>`;
      const h = /^#{1,6} (.+)$/.exec(p);
      return h ? `<h3>${inline(h[1], names)}</h3>` : `<p>${inline(lines.join(" "), names)}</p>`;
    }).join("");
  }
  // Terms whose title or alias has the text; a title that starts with it comes first. No text: all terms, A to Z.
  function find(nodes, text) {
    const q = String(text).trim().toLowerCase();
    const rank = n => {
      const t = n.title.toLowerCase();
      if (!q || t.startsWith(q)) return 0;
      if (t.includes(q)) return 1;
      return n.aliases.some(a => a.toLowerCase().includes(q)) ? 2 : 3;
    };
    return nodes.map(n => [rank(n), n]).filter(([r]) => r < 3)
      .sort((a, b) => a[0] - b[0] || a[1].title.localeCompare(b[1].title)).map(([, n]) => n);
  }

  const api = { esc, slug, nameIndex, termLink, render, find };
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Dictionary = api;
})(typeof globalThis !== "undefined" ? globalThis : this);
