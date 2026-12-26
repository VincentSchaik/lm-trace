// Math code (LaTeX) in an answer, shown as plain text: "$17 \times 1.35 = 22.95$" → "17 × 1.35 = 22.95".
// A $ can also be money, so only text that is clearly math changes. Math that this file does not know stays as the
// model wrote it. Pure functions, without the page, so node can test them: node --test tests/
(function (root) {
  const SYMBOL = { times: "×", cdot: "·", div: "÷", approx: "≈", neq: "≠", ne: "≠", leq: "≤", le: "≤", geq: "≥", ge: "≥", pm: "±",
    rightarrow: "→", to: "→", Rightarrow: "⇒", implies: "⇒", infty: "∞", sum: "∑", pi: "π", ldots: "…", dots: "…", cdots: "…", quad: " ", qquad: " " };
  const SUP = { 0: "⁰", 1: "¹", 2: "²", 3: "³", 4: "⁴", 5: "⁵", 6: "⁶", 7: "⁷", 8: "⁸", 9: "⁹", "+": "⁺", "-": "⁻", n: "ⁿ" };
  const SUB = { 0: "₀", 1: "₁", 2: "₂", 3: "₃", 4: "₄", 5: "₅", 6: "₆", 7: "₇", 8: "₈", 9: "₉" };
  const script = (s, map, mark) => [...s].every(c => map[c]) ? [...s].map(c => map[c]).join("") : s.length > 1 ? `${mark}(${s})` : mark + s;
  const group = s => /^[\w.,%\uE000]+$/.test(s.trim()) ? s.trim() : `(${s.trim()})`;

  // One math expression as plain text, or null when a part of it is not known.
  function convert(tex) {
    let s = tex.replace(/\\(?:left|right)(?![A-Za-z])/g, "").replace(/\\[,;:! ]/g, " ").replace(/\\([%#&_])/g, (_, c) => c === "_" ? "\uE001" : c);
    for (let i = 0; i < 8; i++) {  // from the inside out
      const before = s;
      s = s.replace(/\\(?:text|textbf|mathbf|mathrm|boxed)\s*\{([^{}]*)\}/g, "$1")
        .replace(/\\[dt]?frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}/g, (_, a, b) => `${group(a)}/${group(b)}`)
        .replace(/\\sqrt\s*\{([^{}]*)\}/g, (_, a) => `√${group(a)}`)
        .replace(/\^\{([^{}]*)\}/g, (_, a) => script(a, SUP, "^")).replace(/_\{([^{}]*)\}/g, (_, a) => script(a, SUB, "_"));
      if (s === before) break;
    }
    s = s.replace(/\^([0-9n])/g, (_, a) => script(a, SUP, "^")).replace(/_([0-9])/g, (_, a) => script(a, SUB, "_"))
      .replace(/\\([A-Za-z]+)/g, (m, c) => Object.hasOwn(SYMBOL, c) ? SYMBOL[c] : m);
    return /[\\{}]/.test(s) ? null : s.replace(/\uE001/g, "_").replace(/[ \t]+/g, " ").trim();
  }

  // Is the text between two $ math, and not money? "$5 and $6" is money.
  function isMath(s) {
    if (/\\[A-Za-z]|[\^_]\{/.test(s) || /^[A-Za-z]$/.test(s)) return true;
    return /[=+*/^_<>-]/.test(s) && !/[A-Za-z]{2}/.test(s);
  }

  function inText(t) {
    const use = (m, a) => convert(a) ?? m;
    return t.replace(/\\\$/g, "\uE000")  // \$ is always a money sign
      .replace(/\$\$([^$]+)\$\$/g, use).replace(/\\\[([\s\S]+?)\\\]/g, use).replace(/\\\(([\s\S]+?)\\\)/g, use)
      .replace(/\$(?!\s)([^$\n]*[^$\s])\$(?!\d)/g, (m, a) => isMath(a) ? use(m, a) : m)
      .replace(/(^|\s)\\(times|div|cdot|approx)(?=\s|$)/gm, (_, sp, c) => sp + SYMBOL[c])
      .replace(/\uE000/g, "$$");
  }

  // The answer with its math as plain text. Code (`…` and ``` blocks) does not change.
  const mathText = t => String(t ?? "").split(/(```[\s\S]*?(?:```|$)|`[^`\n]+`)/).map((p, i) => i % 2 ? p : inText(p)).join("");

  const api = { mathText };
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.MathText = api;
})(typeof globalThis !== "undefined" ? globalThis : this);
