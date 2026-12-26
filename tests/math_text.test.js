// Tests for math-text.js: math code in an answer as plain text. Run: node --test tests/
const test = require("node:test");
const assert = require("node:assert/strict");
const { mathText } = require("../math-text.js");
const same = t => assert.equal(mathText(t), t);

test("money and math in one line (a real answer)", () => {
  assert.equal(mathText("1. Cost of 17 pens at $1.35 each: $17 \\times 1.35 = 22.95$"), "1. Cost of 17 pens at $1.35 each: 17 × 1.35 = 22.95");
  assert.equal(mathText("4. Change from $50: $50 - 35.55 = 14.45$"), "4. Change from $50: 50 - 35.55 = 14.45");
  assert.equal(mathText("17 pens $\\times$ \\$1.35 = \\$22.95"), "17 pens × $1.35 = $22.95");
  assert.equal(mathText("$\\$22.95 + \\$12.60 = \\$35.55$"), "$22.95 + $12.60 = $35.55");
});

test("money does not change", () => {
  same("The cost of 17 pens at $1.35 each is $22.95.");
  same("It costs $5-$10, or $5/$6, and **$14.45** in change.");
  same("The total is 22.95 + 12.60 = $35.55. The change from a $50 bill is 50 - 35.55 = $14.45.");
  same("Pay $5 and get US$ back.");
});

test("fractions, powers, roots and the other delimiters", () => {
  assert.equal(mathText("about \\( \\frac{500}{2979.6} \\) ETH"), "about 500/2979.6 ETH");
  assert.equal(mathText("\\[ FV = P_0 \\times (1 + r)^n \\]"), "FV = P₀ × (1 + r)ⁿ");
  assert.equal(mathText("$$\\frac{a + b}{2} \\approx \\sqrt{x^{10}}$$"), "(a + b)/2 ≈ √(x¹⁰)");
  assert.equal(mathText("\\( r = 10\\% \\) and $x^{ab}$"), "r = 10% and x^(ab)");
  assert.equal(mathText("$\\boxed{\\text{Total} = 42}$"), "Total = 42");
});

test("unknown math, code and paths stay as they are", () => {
  same("$\\int_0^1 x dx$");
  same("Use `$a \\times b$` here.");
  same("```\n$17 \\times 2$\n```");
  same("Open C:\\times\\new.");
  assert.equal(mathText(null), "");
});
