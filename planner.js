// The planners of the Planning page: the parts without the page, so node can test them: node --test tests/
// ReAct prompt: the model writes THOUGHT and ACTION as plain text, and the harness parses them.
// Plan first: the model writes its plan with the update_plan tool, and the harness keeps it.
(function (root) {
  // The instructions that the harness adds to the system prompt for ReAct prompt. One step per model call; the
  // final_answer tool ends the loop. The tool note (one line per tool) comes after it.
  const REACT_PROMPT = `# ReAct (Reason and Act)
You are a ReAct agent that performs exactly ONE step per turn.

## ReAct Format
You use the following format for each step:
THOUGHT: [Your reasoning about what to do next]
ACTION:
{"tool": "a_tool_name", "kwargs": {"param": "value"}}

An observation will be provided after each action. You do not generate the observation yourself.

## ReAct Completion
To provide the final answer to the task, use an action blob with "tool": "final_answer".
It is the only way to complete the task, else you will be stuck in a loop.
So your final output should look like this:
ACTION:
{"tool": "final_answer", "kwargs": "insert your final answer here"}

Use the \`final_answer\` tool when you are completely done with all subtasks and have the final answer ready.
You can also use \`final_answer\` to directly reply to a user's question without using any other tools.`;

  // The instructions for Plan first, and the tool that the harness runs itself (it never leaves the page).
  const PLAN_PROMPT = `# Planning
Before you start, call update_plan with a short plan: the steps to complete the task, in order.
Work on one step at a time. After each step, call update_plan to mark that step completed and the next step in_progress.
If a result shows that the plan is wrong, call update_plan with a new plan.
When all the steps are completed, give the final answer.`;
  const STATUSES = ["pending", "in_progress", "completed"];
  const UPDATE_PLAN = {
    type: "function",
    function: {
      name: "update_plan",
      description: "Write or update your plan: the list of steps to complete the task, each with its status. Call it first, with all the steps. "
        + "Call it again after each step, with the full list, to mark the step completed and the next step in_progress. Returns the plan as the harness keeps it.",
      parameters: {
        type: "object",
        properties: {
          plan: {
            type: "array",
            description: "All the steps, in order",
            items: {
              type: "object",
              properties: {
                step: { type: "string", description: "What to do, in a few words, for example: Add 4.6 and 6.685" },
                status: { type: "string", enum: STATUSES, description: "pending, in_progress (only one step at a time) or completed" },
              },
              required: ["step", "status"],
            },
          },
        },
        required: ["plan"],
      },
    },
  };

  // ask_user: a tool that the harness runs itself. It shows the question to the user and ends the turn: the harness,
  // not the model, gives control back to the user. The answer of the user comes in the next user message.
  const ASK_USER = {
    name: "ask_user",
    description: "Ask the user a question when the task is not clear or a detail that you need is missing, for example which currency or which city. "
      + "Do not ask for facts that a tool can find. The harness shows the question to the user and ends this turn. The answer of the user comes in the next message.",
    params: [{ name: "question", type: "string", required: true, description: "One short question for the user, for example: Which currency do you want the price in?" }],
  };
  // What the model gets back for ask_user (tools parameter only: with ReAct prompt, the next user message is the observation).
  const ASK_RESULT = "The question is shown to the user. This turn ends. The answer of the user comes in the next message.";

  // The JSON object that starts at text[i] ("{"), to its matching "}". Braces in strings do not count.
  function balanced(text, i) {
    let depth = 0, str = false, esc = false;
    for (let j = i; j < text.length; j++) {
      const c = text[j];
      if (str) { if (esc) esc = false; else if (c === "\\") esc = true; else if (c === '"') str = false; continue; }
      if (c === '"') str = true;
      else if (c === "{") depth++;
      else if (c === "}" && --depth === 0) return text.slice(i, j + 1);
    }
    return null;
  }

  // The final answer from the kwargs of final_answer: text, or an object with one text in it.
  function finalText(kw) {
    if (typeof kw === "string") return kw;
    if (kw && typeof kw === "object") {
      for (const k of ["answer", "final_answer", "text", "result"]) if (typeof kw[k] === "string") return kw[k];
      const vals = Object.values(kw);
      if (vals.length === 1 && typeof vals[0] !== "object") return String(vals[0]);
      return JSON.stringify(kw);
    }
    return kw == null ? "" : String(kw);
  }

  // Parse a ReAct reply: THOUGHT, then ACTION with a JSON object {"tool", "kwargs"}.
  // Returns { thought, action (the text after ACTION:), raw (the JSON text), call: {name, args, error} or null,
  //   final: the final answer or null, fixes: [what the harness fixed], fakeObs: the model wrote an OBSERVATION itself }.
  function parseReact(text) {
    text = String(text ?? "");
    const out = { thought: "", action: "", raw: "", call: null, final: null, fixes: [], fakeObs: false, noLabel: false };
    const th = /THOUGHT:\s*([\s\S]+?)(?=ACTION:|OBSERVATION:|$)/i.exec(text);
    const ac = /ACTION:\s*([\s\S]+?)(?=THOUGHT:|OBSERVATION:|$)/i.exec(text);
    out.thought = th ? th[1].trim() : "";
    out.fakeObs = /OBSERVATION:/i.test(text);
    let where = ac ? ac[1] : "";
    // No ACTION label, but a tool call in JSON: the harness still reads it, and says so.
    if (!ac && /"tool"\s*:/.test(text)) { where = text; out.noLabel = true; }
    out.action = where.trim();
    const s = where.indexOf("{");
    if (s < 0) { if (ac) out.call = { name: "", args: null, error: "ACTION has no JSON object." }; return out; }
    let raw = balanced(where, s) ?? where.slice(s);
    out.raw = raw;
    let j;
    try { j = JSON.parse(raw); }
    catch (e) {
      // A comma before } or ]: the format of the instructions in some sources. The harness removes it.
      const fixed = raw.replace(/,(\s*[}\]])/g, "$1");
      try { j = JSON.parse(fixed); out.fixes.push("removed a comma before a closing brace"); }
      catch { out.call = { name: "", args: null, error: `ACTION is not valid JSON: ${e.message}` }; return out; }
    }
    if (!j || typeof j !== "object" || Array.isArray(j)) { out.call = { name: "", args: null, error: "ACTION must be a JSON object." }; return out; }
    const name = String(j.tool ?? "");
    if (!name) { out.call = { name: "", args: null, error: 'ACTION has no "tool".' }; return out; }
    if (name === "final_answer") { out.final = finalText(j.kwargs); return out; }
    out.call = { name, args: j.kwargs ?? {}, error: null };
    return out;
  }

  // Check the arguments of update_plan. Small mistakes are fixed (a step as plain text, "done" for completed).
  // Returns { plan: [{step, status}] or null, errors, fixes }.
  const STATUS_FIX = { done: "completed", complete: "completed", finished: "completed", "in progress": "in_progress", "in-progress": "in_progress",
    active: "in_progress", doing: "in_progress", current: "in_progress", todo: "pending", "to do": "pending", "not started": "pending" };
  function checkPlan(args) {
    const errors = [], fixes = [];
    let list = args && typeof args === "object" ? args.plan : null;
    if (typeof list === "string") { try { list = JSON.parse(list); fixes.push("plan: the JSON text becomes a list"); } catch {} }
    if (!Array.isArray(list)) return { plan: null, errors: ['"plan" must be a list of steps: [{"step": "…", "status": "pending"}].'], fixes };
    if (!list.length) return { plan: null, errors: ['"plan" has no steps.'], fixes };
    const plan = list.map((x, i) => {
      if (typeof x === "string") { fixes.push(`step ${i + 1}: the text becomes a step with the status pending`); return { step: x, status: "pending" }; }
      const step = typeof x?.step === "string" ? x.step.trim() : "";
      let status = typeof x?.status === "string" ? x.status.trim().toLowerCase() : "";
      if (!step) errors.push(`Step ${i + 1} has no "step" text.`);
      if (STATUS_FIX[status]) { fixes.push(`step ${i + 1}: the status "${x.status}" becomes ${STATUS_FIX[status]}`); status = STATUS_FIX[status]; }
      if (!STATUSES.includes(status)) errors.push(`Step ${i + 1}: "status" must be one of: ${STATUSES.join(", ")}.`);
      return { step, status };
    });
    return { plan: errors.length ? null : plan, errors, fixes };
  }

  const openSteps = plan => (plan || []).filter(s => s.status !== "completed");
  const planLines = plan => (plan || []).map(s => `${s.status === "completed" ? "[x]" : s.status === "in_progress" ? "[>]" : "[ ]"} ${s.step}`).join("\n");
  // What the model gets back from update_plan.
  function planResult(plan) {
    const done = plan.length - openSteps(plan).length, next = plan.find(s => s.status === "in_progress") || openSteps(plan)[0];
    return `Plan updated: ${done} of ${plan.length} steps completed.${next ? ` Now: ${next.step.replace(/[.!?]+$/, "")}.` : " All steps are completed: give the final answer."}\n${planLines(plan)}`;
  }

  // Keep going: the reply has no tool call, but the task is not finished. The message that the harness adds.
  const REACT_NUDGE = "OBSERVATION: Your reply has no ACTION. Use the ReAct format: THOUGHT, then one ACTION. When you are done, use the final_answer tool.";
  // A reply with text and no tool call, when the only open step is the last one: the reply is that step (often
  // "Give the final answer"). The harness marks it completed and ends the loop, and does not ask the model to continue.
  function answersLastStep(plan, text) {
    const open = openSteps(plan);
    return !!plan?.length && open.length === 1 && open[0] === plan[plan.length - 1] && !!String(text || "").trim();
  }
  function planNudge(plan) {
    return `Your plan has steps that are not completed:\n${planLines(openSteps(plan))}\nContinue with the next step. If the plan is wrong, call update_plan with a new plan.`;
  }

  // ---- Streaming: the harness reads the reply while the model writes it, so it can stop a reply that runs in a loop.
  // A chat completion stream (OpenAI format) becomes the same response as without streaming: one message with content,
  // reasoning_content and tool_calls, the finish_reason and the usage.
  function streamReply() {
    const msg = { role: "assistant", content: "", reasoning_content: "" }, calls = [];
    let finish = null, usage = null, chunks = 0;
    return {
      add(j) {
        chunks++;
        if (j.usage) usage = j.usage;
        const c = j.choices?.[0];
        if (!c) return;
        const d = c.delta || {};
        if (typeof d.content === "string") msg.content += d.content;
        if (typeof d.reasoning_content === "string") msg.reasoning_content += d.reasoning_content;
        for (const t of d.tool_calls || []) {
          const k = t.index ?? calls.length, cur = calls[k] || (calls[k] = { id: t.id, type: t.type || "function", function: { name: "", arguments: "" } });
          if (t.id) cur.id = t.id;
          if (t.function?.name) cur.function.name += t.function.name;
          if (t.function?.arguments) cur.function.arguments += t.function.arguments;
        }
        if (c.finish_reason) finish = c.finish_reason;
      },
      // What the model wrote so far: thinking, then text.
      text: () => msg.reasoning_content + msg.content,
      chunks: () => chunks,
      result(finishOverride) {
        const m = { role: "assistant", content: msg.content };
        if (msg.reasoning_content) m.reasoning_content = msg.reasoning_content;
        const tc = calls.filter(Boolean);
        if (tc.length) m.tool_calls = tc;
        return { choices: [{ index: 0, message: m, finish_reason: finishOverride || finish }], usage };
      },
    };
  }
  // The loop guard: the reply ends in this many characters of white space (empty lines) and nothing else. A model in
  // this loop writes only new lines until Max tokens. Normal text, thinking or JSON never has so many in a row.
  const LOOP_CHARS = 200;
  function emptyLoop(text, n = LOOP_CHARS) {
    const t = String(text ?? "");
    if (t.length < n) return false;
    return !/\S/.test(t.slice(-n));
  }

  // The line in the Plan box when there is no valid plan to show, or when the last update of the plan was not valid.
  // The box is there from the start, so the plan never appears without a reason. steps: the steps of the turn.
  function planNote(steps, { plan = null, done = false } = {}) {
    let bad = 0;  // the update_plan calls with errors since the last valid plan
    for (const s of steps || []) {
      if (s.type !== "check") continue;
      s.calls.forEach((c, i) => { if (c.name === "update_plan") bad = s.checks[i].errors.length ? bad + 1 : 0; });
    }
    if (plan) return bad ? (bad === 1 ? "the last update was not valid" : `the last ${bad} updates were not valid`) : "";
    const tries = `${bad} ${bad === 1 ? "try" : "tries"}`;
    if (done) return bad ? `No valid plan after ${tries}` : "No plan";
    return bad ? `The plan of the model was not valid (${tries}). The harness sent the error back, so the model can try again.` : "Waiting for the plan of the model";
  }

  const api = { streamReply, planNote, emptyLoop, LOOP_CHARS, REACT_PROMPT, PLAN_PROMPT, UPDATE_PLAN, ASK_USER, ASK_RESULT, STATUSES, balanced, finalText, parseReact, checkPlan, openSteps, answersLastStep, planLines, planResult, REACT_NUDGE, planNudge };
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Planner = api;
})(typeof globalThis !== "undefined" ? globalThis : this);
