// Tests for planner.js: the ReAct parser and the plan of the Planning page. Run: node --test tests/
const test = require("node:test");
const assert = require("node:assert/strict");
const P = require("../planner.js");

test("parseReact: THOUGHT and ACTION with a tool call", () => {
  const r = P.parseReact('THOUGHT: First, I need to add 4.6 and 6.685.\nACTION:\n{"tool": "add", "kwargs": {"a": "4.6", "b": "6.685"}}');
  assert.equal(r.thought, "First, I need to add 4.6 and 6.685.");
  assert.deepEqual(r.call, { name: "add", args: { a: "4.6", b: "6.685" }, error: null });
  assert.equal(r.final, null);
  assert.equal(r.fakeObs, false);
});

test("parseReact: final_answer ends the loop", () => {
  assert.equal(P.parseReact('THOUGHT: Done.\nACTION:\n{"tool": "final_answer", "kwargs": "42.0"}').final, "42.0");
  assert.equal(P.parseReact('ACTION: {"tool": "final_answer", "kwargs": {"answer": "The result is 42."}}').final, "The result is 42.");
  assert.equal(P.parseReact('ACTION: {"tool": "final_answer", "kwargs": 42}').final, "42");
});

test("parseReact: a comma before } is fixed, and said", () => {
  const r = P.parseReact('ACTION:\n{\n"tool": "multiply",\n"kwargs": {"a": 11.285, "b": 4},\n}');
  assert.equal(r.call.name, "multiply");
  assert.deepEqual(r.fixes, ["removed a comma before a closing brace"]);
});

test("parseReact: the JSON ends at its own brace, also in a code fence", () => {
  const r = P.parseReact('THOUGHT: x\nACTION:\n```json\n{"tool": "add", "kwargs": {"a": 1, "b": "}"}}\n```\nI will wait.');
  assert.deepEqual(r.call.args, { a: 1, b: "}" });
});

test("parseReact: an OBSERVATION written by the model is flagged, and not read as the action", () => {
  const r = P.parseReact('THOUGHT: add\nACTION: {"tool": "add", "kwargs": {"a": 1, "b": 2}}\nOBSERVATION: 3\nTHOUGHT: now multiply');
  assert.equal(r.fakeObs, true);
  assert.equal(r.call.name, "add");
});

test("parseReact: errors go back to the model", () => {
  assert.equal(P.parseReact("THOUGHT: I will add.").call, null);  // no ACTION: no call
  assert.match(P.parseReact("ACTION: add 1 and 2").call.error, /no JSON/);
  assert.match(P.parseReact('ACTION: {"tool": add}').call.error, /not valid JSON/);
  assert.match(P.parseReact('ACTION: {"kwargs": {}}').call.error, /no "tool"/);
});

test("parseReact: a tool call without the ACTION label is still read", () => {
  const r = P.parseReact('{"tool": "add", "kwargs": {"a": 1, "b": 2}}');
  assert.equal(r.noLabel, true);
  assert.equal(r.call.name, "add");
});

test("checkPlan: a valid plan", () => {
  const r = P.checkPlan({ plan: [{ step: "Add", status: "in_progress" }, { step: "Multiply", status: "pending" }] });
  assert.deepEqual(r.errors, []);
  assert.equal(r.plan.length, 2);
});

test("checkPlan: small mistakes are fixed", () => {
  const r = P.checkPlan({ plan: ["Add", { step: "Multiply", status: "done" }, { step: "Subtract", status: "In Progress" }] });
  assert.deepEqual(r.plan.map(s => s.status), ["pending", "completed", "in_progress"]);
  assert.equal(r.fixes.length, 3);
  assert.equal(P.checkPlan({ plan: '[{"step": "Add", "status": "pending"}]' }).plan.length, 1);
});

test("checkPlan: real mistakes are errors", () => {
  assert.match(P.checkPlan({}).errors[0], /must be a list/);
  assert.match(P.checkPlan({ plan: [] }).errors[0], /no steps/);
  assert.match(P.checkPlan({ plan: [{ step: "Add", status: "maybe" }] }).errors[0], /must be one of/);
  assert.equal(P.checkPlan({ plan: [{ status: "pending" }] }).plan, null);
});

test("planResult and planNudge", () => {
  const plan = [{ step: "Add", status: "completed" }, { step: "Multiply", status: "in_progress" }, { step: "Subtract", status: "pending" }];
  assert.equal(P.planResult(plan), "Plan updated: 1 of 3 steps completed. Now: Multiply.\n[x] Add\n[>] Multiply\n[ ] Subtract");
  assert.match(P.planResult(plan.map(s => ({ ...s, status: "completed" }))), /All steps are completed/);
  assert.equal(P.planNudge(plan), "Your plan has steps that are not completed:\n[>] Multiply\n[ ] Subtract\nContinue with the next step. If the plan is wrong, call update_plan with a new plan.");
});

test("answersLastStep: only the last step is open and the reply has text", () => {
  const st = (...a) => a.map((status, i) => ({ step: `Step ${i + 1}`, status }));
  assert.equal(P.answersLastStep(st("completed", "completed", "in_progress"), "The answer is 42."), true);
  assert.equal(P.answersLastStep(st("completed", "completed", "pending"), "The answer is 42."), true);
  assert.equal(P.answersLastStep(st("completed", "in_progress", "pending"), "The answer is 42."), false);  // two open steps
  assert.equal(P.answersLastStep(st("completed", "in_progress", "completed"), "The answer is 42."), false);  // the open step is not the last
  assert.equal(P.answersLastStep(st("completed", "completed", "in_progress"), "  "), false);  // no text
  assert.equal(P.answersLastStep(st("completed", "completed"), "Done."), false);  // no open step: the normal end
  assert.equal(P.answersLastStep(null, "Done."), false);
});

test("parseReact: ask_user is a tool call, not the final answer", () => {
  const r = P.parseReact('THOUGHT: The currency is missing.\nACTION:\n{"tool": "ask_user", "kwargs": {"question": "Which currency?"}}');
  assert.deepEqual(r.call, { name: "ask_user", args: { question: "Which currency?" }, error: null });
  assert.equal(r.final, null);
  assert.equal(P.ASK_USER.params[0].name, "question");
});

test("streamReply: chunks become one message, as without streaming", () => {
  const s = P.streamReply();
  s.add({ choices: [{ delta: { role: "assistant", reasoning_content: "I add." }, finish_reason: null }] });
  s.add({ choices: [{ delta: { tool_calls: [{ index: 0, id: "7", type: "function", function: { name: "add", arguments: "" } }] }, finish_reason: null }] });
  s.add({ choices: [{ delta: { tool_calls: [{ index: 0, function: { arguments: "{\"a\":1," } }] }, finish_reason: null }] });
  s.add({ choices: [{ delta: { tool_calls: [{ index: 0, function: { arguments: "\"b\":2}" } }] }, finish_reason: null }] });
  s.add({ choices: [{ delta: {}, finish_reason: "tool_calls" }] });
  s.add({ choices: [], usage: { prompt_tokens: 10, completion_tokens: 5 } });
  assert.deepEqual(s.result(), { choices: [{ index: 0, message: { role: "assistant", content: "", reasoning_content: "I add.",
    tool_calls: [{ id: "7", type: "function", function: { name: "add", arguments: "{\"a\":1,\"b\":2}" } }] }, finish_reason: "tool_calls" }], usage: { prompt_tokens: 10, completion_tokens: 5 } });
  assert.equal(s.result("loop").choices[0].finish_reason, "loop");
});

test("emptyLoop: only a long run of empty lines at the end", () => {
  assert.equal(P.emptyLoop("\n".repeat(P.LOOP_CHARS)), true);
  assert.equal(P.emptyLoop("Thinking.\n" + "\n".repeat(P.LOOP_CHARS)), true);
  assert.equal(P.emptyLoop("\n".repeat(P.LOOP_CHARS - 1)), false);
  assert.equal(P.emptyLoop("\n".repeat(300) + "x"), false);
  assert.equal(P.emptyLoop("a normal answer ".repeat(40)), false);
});

test("planNote: what the Plan box says when there is no valid plan", () => {
  const { planNote } = require("../planner.js");
  const chk = (...oks) => ({ type: "check", calls: oks.map(() => ({ name: "update_plan" })), checks: oks.map(ok => ({ errors: ok ? [] : ["x"] })) });
  const add = { type: "check", calls: [{ name: "add" }], checks: [{ errors: ["x"] }] };
  assert.equal(planNote([]), "Waiting for the plan of the model");
  assert.match(planNote([chk(false)]), /not valid \(1 try\)/);
  assert.match(planNote([chk(false), add, chk(false)]), /not valid \(2 tries\)/);
  assert.equal(planNote([chk(false)], { done: true }), "No valid plan after 1 try");
  assert.equal(planNote([], { done: true }), "No plan");
  assert.equal(planNote([chk(false), chk(true)], { plan: [{}] }), "");
  assert.equal(planNote([chk(true), chk(false)], { plan: [{}] }), "the last update was not valid");
});
