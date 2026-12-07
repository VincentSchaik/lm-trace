// Tests for reflexion.js: the prompts, the verdict and the lessons file of the Reflexion tab. Run: node --test tests/
const test = require("node:test");
const assert = require("node:assert/strict");
const R = require("../reflexion.js");

test("fill: each {{name}} becomes its value; an unknown name stays", () => {
  assert.equal(R.fill("Task: {{user_prompt}} / {{ nope }}", { user_prompt: "Add 2 and 3" }), "Task: Add 2 and 3 / {{ nope }}");
  assert.deepEqual(R.slots(R.EVAL_PROMPT), ["user_prompt", "system_constraints", "trajectory", "tool_outputs", "final_output"]);
  assert.deepEqual(R.slots(R.REFL_PROMPT), ["user_prompt", "trajectory", "final_output", "evaluation", "lessons"]);
});

test("parseVerdict: JSON with text around it, and small differences", () => {
  const r = R.parseVerdict('Here it is:\n{"rationale": "ok", "failed_criterion": "Task Completion", "verdict": "fail", "remediation": "Round up."}');
  assert.equal(r.error, null);
  assert.deepEqual(r.e, { criteria: null, rationale: "ok", failed_criterion: "TASK_COMPLETION", verdict: "FAIL", remediation: "Round up.", conflict: false });
  assert.equal(R.parseVerdict('{"rationale": "", "failed_criterion": "NONE", "verdict": "PASS", "remediation": "null"}').e.remediation, null);
});

test("parseVerdict: no JSON, or no verdict, is an error", () => {
  assert.match(R.parseVerdict("PASS").error, /no JSON/);
  assert.match(R.parseVerdict('{"verdict": "MAYBE"}').error, /verdict/);
  assert.match(R.parseVerdict("{oops}").error, /not valid/);
});

test("lessons: format, parse, and the newest n of the same task", () => {
  const list = [
    { task: "Split the bill", date: "2026-12-07 14:03", trial: 1, criterion: "TASK_COMPLETION", text: "I forgot to round.\nNext time, I will round up." },
    { task: "Other task", date: "2026-12-07 14:05", trial: 1, criterion: "FAITHFULNESS", text: "I guessed." },
    { task: "split  the BILL", date: "2026-12-07 14:06", trial: 2, criterion: "CONSTRAINT_ADHERENCE", text: "I added text." },
  ];
  const md = R.formatLessons(list);
  assert.match(md, /^# Reflexion lessons/);
  assert.match(md, /\n## Split the bill\n\n- 2026-12-07 14:03 · trial 1 · TASK_COMPLETION · I forgot to round. Next time, I will round up.\n- 2026-12-07 14:06 · trial 2/);
  const back = R.parseLessons(md);
  assert.equal(back.length, 3);
  assert.deepEqual(R.lessonsFor(back, "split the bill", 1).map(l => l.trial), [2]);
  assert.deepEqual(R.lessonsFor(back, "Split the bill", 5).map(l => l.trial), [1, 2]);
  assert.equal(R.lessonsFor(back, "Split the bill", 0).length, 0);
});

test("lessonsBlock: nothing without lessons; one line per lesson", () => {
  assert.equal(R.lessonsBlock([]), "");
  assert.equal(R.lessonsBlock([{ text: "I forgot to round." }]), "# Lessons from earlier trials\nYou tried this task before and failed. Use these lessons in this trial:\n- I forgot to round.");
});

test("withContext: the task alone, or with the text of the earlier conversation", () => {
  assert.equal(R.withContext("Add 15% instead.", []), "Add 15% instead.");
  const h = [{ role: "user", content: "It's $80. Add 20% tip." }, { role: "assistant", content: "", tool_calls: [{}] }, { role: "tool", content: "16" },
    { role: "user", content: "OBSERVATION: 96" }, { role: "assistant", content: "The total\nis $96." }];
  assert.equal(R.withContext("Add 15% instead.", h), "Add 15% instead.\n(Earlier conversation, for context:\nUser: It's $80. Add 20% tip.\nAssistant: The total is $96.)");
});

test("parseVerdict: the four criteria, and a PASS that breaks the rule", () => {
  const c = { faithfulness: { result: "PASS", evidence: "a" }, tool_validity: { result: "fail", evidence: "b" }, constraint_adherence: { result: "PASS", evidence: "c" }, task_completion: { result: "PASS", evidence: "d" } };
  const r = R.parseVerdict(JSON.stringify({ criteria: c, rationale: "x", failed_criterion: "NONE", verdict: "PASS", remediation: null }));
  assert.deepEqual(r.e.criteria.map(x => x.name + ":" + x.result), ["Faithfulness:PASS", "Tool validity:FAIL", "Constraints:PASS", "Task completion:PASS"]);
  assert.equal(r.e.conflict, true);
  assert.deepEqual(Object.keys(R.EVAL_SCHEMA.properties), ["criteria", "rationale", "failed_criterion", "verdict", "remediation"]);
});
