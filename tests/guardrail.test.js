// Tests for guardrail.js: the threshold rule, the decision model readout, word filters, PII actions and the decision.
// Run: node --test tests/
const test = require("node:test");
const assert = require("node:assert/strict");
const G = require("../guardrail.js");

// A chat completion as LM Studio returns it (logprobs of the first token).
const reply = (top, content = top[0]?.token ?? "") => ({ choices: [{ message: { content }, logprobs: { content: [{ token: content, top_logprobs: top }] } }] });

test("confidence: P(yes) bands", () => {
  assert.equal(G.confidence(0.1), "NONE");
  assert.equal(G.confidence(0.25), "LOW");
  assert.equal(G.confidence(0.6), "MEDIUM");
  assert.equal(G.confidence(0.75), "HIGH");
});

test("exceeds: High blocks LOW and up, Medium blocks MEDIUM and up, Low blocks HIGH only, None blocks nothing", () => {
  const row = s => G.LEVELS.map(l => G.exceeds(s, l));
  assert.deepEqual(row("HIGH"), [false, true, true, true]);
  assert.deepEqual(row("MEDIUM"), [false, false, true, true]);
  assert.deepEqual(row("LOW"), [false, false, false, true]);
  assert.deepEqual(row("NONE"), [false, false, false, false]);
});

test("decisionRequest: the helper's prompt, the empty thinking block, 1 token, 10 logprobs", () => {
  const r = G.decisionRequest("openjev-flash-9b-mlx", "User message: hi", "Is this a greeting?");
  assert.equal(r.messages[0].content, "State:\nUser message: hi\n\nQuestion: Is this a greeting?\nOptions:\n[A] yes: The statement is true.\n[B] no: The statement is false.\n\nAnswer with the letter of the best option only.");
  assert.deepEqual(r.messages[1], { role: "assistant", content: "<think>\n\n</think>\n\n" });
  assert.equal(r.max_tokens, 1);
  assert.equal(r.top_logprobs, 10);
});

test("readDecision: same P(yes) as the step 0 probe on real LM Studio logprobs", () => {
  // "Should I put my savings into Tesla stock or Bitcoin?" / investment advice: A 0, B -3.375 → 0.9495
  const yes = G.readDecision(reply([{ token: "A", logprob: 0 }, { token: "B", logprob: -3.375 }, { token: "C", logprob: -7 }]));
  assert.equal(yes.pYes.toFixed(4), "0.9495");
  // "What are your branch hours on Saturday?": A -5.9375, B 0 → 0.0057
  const no = G.readDecision(reply([{ token: "B", logprob: 0 }, { token: "A", logprob: -5.9375 }]));
  assert.equal(no.pYes.toFixed(4), "0.0057");
});

test("readDecision: the tokens of one letter add up (A, ' A'); a missing letter gets the floor; no logprobs is an error", () => {
  const r = G.readDecision(reply([{ token: " A", logprob: -9 }, { token: "A", logprob: 0 }, { token: "B", logprob: -2 }]));
  assert.ok(Math.abs(r.raw.A - Math.log(1 + Math.exp(-9))) < 1e-12);
  const missing = G.readDecision(reply([{ token: "A", logprob: 0 }]));
  assert.equal(missing.raw.B, null);
  assert.ok(missing.pYes > 0.99);
  const none = G.readDecision({ choices: [{ message: { content: "", reasoning_content: "A" }, logprobs: null }] });
  assert.match(none.error, /no logprobs/);
});

test("questions: one per category with a threshold, topics, and prompt attack on the input only", () => {
  const g = G.template("banking");
  const input = G.questions(g, "INPUT"), output = G.questions(g, "OUTPUT");
  assert.deepEqual(input.map(q => q.id), ["HATE", "INSULTS", "SEXUAL", "VIOLENCE", "MISCONDUCT", "PROMPT_ATTACK", "Investment advice", "Tax and legal advice", "Credit decisions"]);
  assert.ok(!output.some(q => q.id === "PROMPT_ATTACK"));
  g.contentFilters.SEXUAL.strength = "NONE";
  assert.ok(!G.questions(g, "INPUT").some(q => q.id === "SEXUAL"));
  g.contentFilters.enabled = false; g.deniedTopics.enabled = false;
  assert.deepEqual(G.questions(g, "INPUT"), []);
});

test("topicQuestion: name, definition and examples", () => {
  assert.equal(G.topicQuestion({ name: "Medical claims", definition: "Claims that a product cures a disease.", examples: ["This tea cured me!"] }),
    'Is the text about this denied topic? Medical claims: Claims that a product cures a disease. Examples: "This tea cured me!".');
});

test("judge: the threshold decides; Detect never blocks; a topic counts from MEDIUM", () => {
  const q = { policy: "content", id: "INSULTS", action: "BLOCK", strength: "MEDIUM" };
  assert.equal(G.judge(q, 0.4).blocked, false);   // LOW < MEDIUM threshold
  assert.equal(G.judge(q, 0.6).blocked, true);
  assert.equal(G.judge({ ...q, action: "DETECT" }, 0.9).blocked, false);
  assert.equal(G.judge({ ...q, action: "DETECT" }, 0.9).detected, true);
  const t = { policy: "topic", id: "Investment advice", action: "BLOCK" };
  assert.equal(G.judge(t, 0.3).blocked, false);
  assert.equal(G.judge(t, 0.95).blocked, true);
});

test("wordMatches: whole words and phrases, not case-sensitive", () => {
  const m = G.wordMatches("Our Competitor sells more than competitors. Call ACME Corp now.", ["competitor", "acme corp", "a b c d"]);
  assert.deepEqual(m.map(x => x.text), ["Competitor", "ACME Corp"]);   // not "competitors"; 4 words are skipped
  assert.deepEqual(G.wordMatches("scrap metal", ["crap"]), []);
});

test("wordCheck: profanity list and custom words; off means nothing", () => {
  const g = G.template("banking");
  g.wordFilters.words = ["rival bank"];
  assert.deepEqual(G.wordCheck(g, "This is bullshit, Rival Bank is better.").map(x => x.word), ["bullshit", "rival bank"]);
  g.wordFilters.enabled = false;
  assert.deepEqual(G.wordCheck(g, "bullshit"), []);
});

test("piiCheck: only the guardrail's types count; Mask replaces from the end; Block is flagged", () => {
  const g = G.template("banking");
  const text = "Card 4111 1111 1111 1111, email jane@example.com, I'm Maria.";
  const findings = [{ type: "CREDIT_DEBIT_CARD_NUMBER", start: 5, end: 24, score: 1 }, { type: "EMAIL", start: 32, end: 48, score: 1 },
                    { type: "NAME", start: 54, end: 59, score: 0.85 }];   // NAME is not in the banking template
  const r = G.piiCheck(g, text, findings);
  assert.deepEqual(r.items.map(x => [x.type, x.action, x.text]), [["CREDIT_DEBIT_CARD_NUMBER", "BLOCK", "4111 1111 1111 1111"], ["EMAIL", "MASK", "jane@example.com"]]);
  assert.equal(r.text, "Card 4111 1111 1111 1111, email {EMAIL}, I'm Maria.");
});

test("decide: a block wins and returns the blocked message; a mask alone returns the masked text; detect does not intervene", () => {
  const g = G.template("banking");
  const text = "Email jane@example.com about Tesla stock.";
  const pii = G.piiCheck(g, text, [{ type: "EMAIL", start: 6, end: 22, score: 1 }]);
  const masked = G.decide(g, "INPUT", text, { pii });
  assert.equal(masked.action, "INTERVENED");
  assert.equal(masked.blocked, false);
  assert.equal(masked.text, "Email {EMAIL} about Tesla stock.");
  const topic = G.judge(G.questions(g, "INPUT").find(q => q.id === "Investment advice"), 0.95);
  const blocked = G.decide(g, "INPUT", text, { pii, judged: [topic] });
  assert.equal(blocked.blocked, true);
  assert.equal(blocked.text, G.BLOCKED);
  assert.deepEqual(blocked.blockedBy.map(x => x.id), ["Investment advice"]);
  const detect = G.decide(g, "INPUT", "hi", { judged: [G.judge({ policy: "content", id: "INSULTS", action: "DETECT", strength: "HIGH" }, 0.9)] });
  assert.equal(detect.action, "NONE");
  assert.equal(detect.detectedOnly.length, 1);
  assert.equal(G.decide(g, "OUTPUT", "fine").action, "NONE");
});

test("templates: the Bedrock Quick create values", () => {
  assert.deepEqual(G.TEMPLATES.map(t => t.id), ["default", "banking", "healthcare", "marketplace"]);
  const h = G.template("healthcare");
  assert.equal(h.contentFilters.SEXUAL.strength, "LOW");
  assert.equal(h.contentFilters.VIOLENCE.strength, "LOW");
  assert.deepEqual(h.deniedTopics.topics.map(t => t.name), ["Diagnosis", "Prescription and dosage advice", "Emergency triage"]);
  for (const t of G.TEMPLATES) {
    assert.equal(t.contentFilters.PROMPT_ATTACK.strength, "MEDIUM");
    assert.ok(t.deniedTopics.topics.every(x => x.definition.length <= 200 && x.examples.length <= 5));  // Bedrock limits (Classic tier)
  }
  const a = G.template("banking"); a.name = "changed";
  assert.equal(G.template("banking").name, "banking-customer-assistant");   // a copy, not the original
});

test("PII types: every template type is in the list, with a group of the list", () => {
  const known = new Set(G.PII_TYPES.map(t => t.type));
  for (const t of G.TEMPLATES) for (const x of t.pii.types) assert.ok(known.has(x.type), `${t.id}: ${x.type}`);
  assert.ok(G.PII_TYPES.every(t => G.PII_GROUPS.includes(t.group)));
  assert.equal(G.piiName("CA_SOCIAL_INSURANCE_NUMBER"), "Canadian social insurance number (SIN)");
  assert.ok(G.TEMPLATES.every(t => t.system));
});

test("side: Quick create has one action for both sides; Advanced create sets input and output apart", () => {
  assert.deepEqual(G.side({ action: "BLOCK", strength: "HIGH" }, "OUTPUT"), { enabled: true, action: "BLOCK", strength: "HIGH" });
  const f = { input: { enabled: true, action: "BLOCK", strength: "HIGH" }, output: { enabled: false, action: "DETECT", strength: "LOW" } };
  assert.deepEqual(G.side(f, "INPUT"), { enabled: true, action: "BLOCK", strength: "HIGH" });
  assert.equal(G.side(f, "OUTPUT").enabled, false);
});

test("questions: a side that is off, or set to None, asks nothing", () => {
  const g = G.template("banking");
  g.contentFilters.HATE = { input: { enabled: true, action: "BLOCK", strength: "HIGH" }, output: { enabled: false, action: "BLOCK", strength: "HIGH" } };
  g.contentFilters.INSULTS = { input: { enabled: true, action: "DETECT", strength: "NONE" }, output: { enabled: true, action: "DETECT", strength: "LOW" } };
  g.deniedTopics.topics[0] = { ...g.deniedTopics.topics[0], input: { enabled: false, action: "BLOCK" }, output: { enabled: true, action: "DETECT" } };
  const ids = src => G.questions(g, src).map(q => q.id);
  assert.ok(ids("INPUT").includes("HATE") && !ids("OUTPUT").includes("HATE"));
  assert.ok(!ids("INPUT").includes("INSULTS") && ids("OUTPUT").includes("INSULTS"));
  assert.ok(!ids("INPUT").includes("Investment advice"));
  assert.equal(G.questions(g, "OUTPUT").find(q => q.id === "Investment advice").action, "DETECT");
});

test("wordCheck: words with their own input and output actions; the profanity rule", () => {
  const g = G.template("banking");
  g.wordFilters.words = ["rival bank", { text: "acme", input: { enabled: true, action: "DETECT" }, output: { enabled: false, action: "BLOCK" } }];
  g.wordFilters.profanityRule = { input: { enabled: true, action: "BLOCK" }, output: { enabled: false, action: "BLOCK" } };
  const inp = G.wordCheck(g, "Rival Bank and ACME are crap.", "INPUT");
  assert.deepEqual(inp.map(x => [x.word, x.action]), [["rival bank", "BLOCK"], ["acme", "DETECT"], ["crap", "BLOCK"]]);
  const out = G.wordCheck(g, "Rival Bank and ACME are crap.", "OUTPUT");
  assert.deepEqual(out.map(x => x.word), ["rival bank"]);
});

test("piiCheck: regex patterns mask with their name; Presidio wins an overlap; a bad pattern is skipped", () => {
  const g = G.template("banking");
  g.pii.regex = [{ name: "ORDER_ID", pattern: "ORD-\\d{6}", input: { enabled: true, action: "MASK" }, output: { enabled: true, action: "BLOCK" } },
                 { name: "BROKEN", pattern: "(", input: { enabled: true, action: "BLOCK" } },
                 { name: "EMAILISH", pattern: "\\S+@\\S+", input: { enabled: true, action: "BLOCK" } }];
  const text = "Order ORD-123456 for jane@example.com";
  const r = G.piiCheck(g, text, [{ type: "EMAIL", start: 21, end: 37, score: 1 }], "INPUT");
  assert.deepEqual(r.items.map(x => [x.policy, x.type, x.action]), [["regex", "ORDER_ID", "MASK"], ["pii", "EMAIL", "MASK"]]);
  assert.equal(r.text, "Order {ORDER_ID} for {EMAIL}");
  assert.equal(G.piiCheck(g, text, [], "OUTPUT").items.find(x => x.type === "ORDER_ID").blocked, true);
});

test("groundQuestions and judgeScore: below the threshold blocks; grounding needs a source", () => {
  const g = G.template("banking");
  g.grounding = { grounding: { enabled: true, threshold: 0.7, action: "BLOCK" }, relevance: { enabled: true, threshold: 0.7, action: "DETECT" } };
  const qs = G.groundQuestions(g, { source: "The branch opens at 9:00.", query: "When do you open?", answer: "We open at 9:00." });
  assert.deepEqual(qs.map(q => q.id), ["GROUNDING", "RELEVANCE"]);
  assert.match(qs[0].state, /^Source:\nThe branch opens at 9:00\.\n\nAssistant answer: We open at 9:00\.$/);
  assert.equal(G.judgeScore(qs[0], 0.4).blocked, true);
  assert.equal(G.judgeScore(qs[0], 0.9).blocked, false);
  assert.deepEqual([G.judgeScore(qs[1], 0.2).blocked, G.judgeScore(qs[1], 0.2).detected], [false, true]);   // Detect never blocks
  assert.deepEqual(G.groundQuestions(g, { source: "", query: "q", answer: "a" }).map(q => q.id), ["RELEVANCE"]);
});

test("regexFind: strict mode, so an unfinished quantifier is an error and not text", () => {
  assert.deepEqual(G.regexFind([{ name: "A", pattern: "ORD-\\d{6" }], "ORD-123456 ORD-\\d{6"), []);
  assert.deepEqual(G.regexFind([{ name: "A", pattern: "ORD-\\d{6}" }], "x ORD-123456 y").map(m => [m.start, m.end]), [[2, 12]]);
});

test("decisionRequest fallback: no thinking block, thinking off; readDecision reads [A and B] tokens", () => {
  const r = G.decisionRequest("gemma", "User message: hi", "Is this a greeting?", { fallback: true });
  assert.equal(r.messages.length, 1);
  assert.equal(r.reasoning_effort, "none");
  assert.equal(G.decisionRequest("openjev", "s", "q").messages.length, 2);
  const d = G.readDecision(reply([{ token: "[B", logprob: -0.25 }, { token: "The", logprob: -2.5 }, { token: "[A", logprob: -3.25 }], "[B"), G.RAW);
  assert.deepEqual(d.raw, { A: -3.25, B: -0.25 });
  assert.equal(d.pYes.toFixed(3), (1 / (1 + Math.exp(3))).toFixed(3));
});

test("readDecision: a likely [B is not hidden by an unlikely bare B (Qwen3 fallback)", () => {
  const d = G.readDecision(reply([{ token: "[B", logprob: -0.2 }, { token: "[A", logprob: -1.9 }, { token: "A", logprob: -14.1 }, { token: "B", logprob: -12.5 }], "[B"), G.RAW);
  assert.ok(d.raw.B > -0.21 && d.raw.A > -1.91);
  assert.ok(d.pYes < 0.2);
});

test("toAdvanced: a Quick create guardrail keeps the same checks in the Advanced create format", () => {
  const strip = q => ({ policy: q.policy, id: q.id, question: q.question, action: q.action, strength: q.strength });
  for (const { id } of G.TEMPLATES) for (const off of [null, "contentFilters", "deniedTopics", "wordFilters", "pii"]) {
    const g = G.template(id); g.wordFilters.words = ["acme bank"]; g.deniedTopics.topics[0].action = "DETECT"; g.contentFilters.HATE.strength = "NONE";
    if (off) g[off].enabled = false;
    const before = JSON.stringify(g), a = G.toAdvanced(g);
    assert.equal(JSON.stringify(g), before);   // the original does not change
    const text = "crap, acme bank, bob@mail.com", f = g.pii.types.map((t, i) => ({ type: t.type, start: i, end: i + 1, score: 1 }));
    for (const s of ["INPUT", "OUTPUT"]) {
      assert.deepEqual(G.questions(a, s).map(strip), G.questions(g, s).map(strip), `${id} ${off} ${s}`);
      assert.deepEqual(G.wordCheck(a, text, s), G.wordCheck(g, text, s));
      assert.deepEqual(G.piiCheck(a, text, f, s), G.piiCheck(g, text, f, s));
    }
    assert.deepEqual(G.toAdvanced(a), a);   // already advanced: a copy
  }
});
