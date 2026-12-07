// Reflexion on the Planning page: the parts without the page, so node can test them: node --test tests/
// Three roles: the Actor (the planner loop of the page) does the task; the Evaluator audits the trial and gives the
// verdict (the stop rule); the Self-Reflection model writes a lesson after a failed trial. The lessons are the long-term
// memory: a Markdown file. The trajectory of one trial is the short-term memory.
(function (root) {
  // The Evaluator prompt. {{name}} becomes the data of the trial. Structured output (EVAL_SCHEMA) makes the JSON valid.
  const EVAL_PROMPT = `You are a deterministic QA Evaluator auditing an Actor agent's execution trajectory and terminal output.

# RUBRIC
Evaluate strictly against these four criteria:
1. Faithfulness: Every claim in the Final Output must be strictly entailed by the Tool Observations (zero parametric hallucination).
2. Tool & Argument Validity: All tool arguments must be grounded in context, with no cyclic or repeated failing tool calls.
3. Constraint Adherence: The trajectory and Final Output must strictly obey all System Constraints, formatting rules, and negative guardrails.
4. Task Completion: The Final Output must completely and accurately resolve the User Prompt.

# CONTEXT
- User Prompt: {{user_prompt}}
- System Constraints: {{system_constraints}}
- Execution Trajectory:
{{trajectory}}
- Tool Observations:
{{tool_outputs}}
- Final Output: {{final_output}}

# INSTRUCTIONS
Audit each criterion objectively. Do not calculate numbers yourself: check each number in the Final Output and in the tool arguments against the Tool Observations and the User Prompt. If any single criterion is violated, the verdict must be FAIL.

# OUTPUT SCHEMA
Return strictly valid JSON with keys in this exact sequence:
{
  "criteria": {
    "faithfulness": { "result": "<PASS | FAIL>", "evidence": "<string: short, specific>" },
    "tool_validity": { "result": "<PASS | FAIL>", "evidence": "<string: short, specific>" },
    "constraint_adherence": { "result": "<PASS | FAIL>", "evidence": "<string: short, specific>" },
    "task_completion": { "result": "<PASS | FAIL>", "evidence": "<string: short, specific>" }
  },
  "rationale": "<string: 1-2 sentences auditing rubric compliance with specific evidence>",
  "failed_criterion": "<NONE | FAITHFULNESS | TOOL_VALIDITY | CONSTRAINT_ADHERENCE | TASK_COMPLETION>",
  "verdict": "<PASS | FAIL>",
  "remediation": "<string: null if PASS; concise corrective directive for the Actor if FAIL>"
}`;

  const CRITERIA = ["NONE", "FAITHFULNESS", "TOOL_VALIDITY", "CONSTRAINT_ADHERENCE", "TASK_COMPLETION"];
  // The four criteria of the rubric, each judged on its own before the verdict: key in the JSON, and its name.
  const RUBRIC = [["faithfulness", "Faithfulness"], ["tool_validity", "Tool validity"], ["constraint_adherence", "Constraints"], ["task_completion", "Task completion"]];
  const CHECK = { type: "object", properties: { result: { type: "string", enum: ["PASS", "FAIL"] }, evidence: { type: "string" } }, required: ["result", "evidence"], additionalProperties: false };
  // response_format of the Evaluator request: LM Studio only lets the model write JSON that fits this schema.
  const EVAL_SCHEMA = {
    type: "object",
    properties: {
      criteria: { type: "object", properties: Object.fromEntries(RUBRIC.map(([k]) => [k, CHECK])), required: RUBRIC.map(([k]) => k), additionalProperties: false },
      rationale: { type: "string" },
      failed_criterion: { type: "string", enum: CRITERIA },
      verdict: { type: "string", enum: ["PASS", "FAIL"] },
      remediation: { type: ["string", "null"] },
    },
    required: ["criteria", "rationale", "failed_criterion", "verdict", "remediation"],
    additionalProperties: false,
  };

  const REFL_PROMPT = `You are the Self-Reflection module of an agent. The Actor failed a task.
Read the full trajectory and the Evaluator's audit, and write one lesson
that helps the Actor succeed in the next trial.

# CONTEXT
- User Prompt: {{user_prompt}}
- Execution Trajectory:
{{trajectory}}
- Final Output: {{final_output}}
- Evaluator Audit: {{evaluation}}
- Earlier Lessons:
{{lessons}}

# INSTRUCTIONS
Find the root cause: the first step where the trajectory went wrong, and why.
Then write what to do differently in the next trial, in concrete steps.
If the Actor made a mistake that an earlier lesson already names, say why that lesson was not enough,
and give a more concrete step. Do not solve the task yourself.

# OUTPUT
2-4 sentences of plain text, in the first person: "I ... Next time, I will ..."`;

  // Put the data into a prompt. An unknown {{name}} stays as it is, so a typo shows in the prompt.
  const fill = (tpl, vars) => String(tpl).replace(/\{\{\s*([a-z_]+)\s*\}\}/g, (m, k) => (k in vars ? String(vars[k]) : m));
  // The names a prompt uses, in order, once each.
  const slots = tpl => [...new Set([...String(tpl).matchAll(/\{\{\s*([a-z_]+)\s*\}\}/g)].map(m => m[1]))];

  // Two runs are the same task when the text is the same, apart from case and spaces.
  const taskKey = t => String(t ?? "").replace(/\s+/g, " ").trim().toLowerCase();
  const oneLine = t => String(t ?? "").replace(/\s+/g, " ").trim();

  // The verdict from the reply of the Evaluator. A thinking model can write text around the JSON: the first { to the
  // last } is the object. Returns { e, error }.
  function parseVerdict(text) {
    const t = String(text ?? ""), s = t.indexOf("{"), end = t.lastIndexOf("}");
    if (s < 0 || end < s) return { e: null, error: "The reply has no JSON object." };
    let e;
    try { e = JSON.parse(t.slice(s, end + 1)); } catch (err) { return { e: null, error: `The JSON is not valid: ${err.message}` }; }
    const verdict = String(e.verdict ?? "").trim().toUpperCase();
    if (verdict !== "PASS" && verdict !== "FAIL") return { e: null, error: 'The JSON has no "verdict" PASS or FAIL.' };
    let crit = String(e.failed_criterion ?? "NONE").trim().toUpperCase().replace(/[\s&-]+/g, "_");
    if (!CRITERIA.includes(crit)) crit = verdict === "PASS" ? "NONE" : crit || "NONE";
    const rem = e.remediation == null || /^(null|none|n\/a)?$/i.test(String(e.remediation).trim()) ? null : String(e.remediation);
    // The four criteria, if the reply has them (an older prompt may not). conflict: a criterion FAILs, but the verdict
    // is PASS, against the rule of the rubric.
    const c = e.criteria && typeof e.criteria === "object" ? e.criteria : null;
    const criteria = c ? RUBRIC.map(([key, name]) => {
      const x = c[key] || {}, r = String(x.result ?? "").trim().toUpperCase();
      return { key, name, result: r === "PASS" || r === "FAIL" ? r : "?", evidence: String(x.evidence ?? "") };
    }) : null;
    const conflict = !!criteria && verdict === "PASS" && criteria.some(x => x.result === "FAIL");
    return { e: { criteria, rationale: String(e.rationale ?? ""), failed_criterion: crit, verdict, remediation: rem, conflict }, error: null };
  }

  // ---- Long-term memory: reflexion-memory/lessons.md. One section per task; one line per lesson, newest last.
  //   ## <task>
  //   - 2026-12-07 14:03 · trial 1 · TASK_COMPLETION · I did … Next time, I will …
  const HEAD = "# Reflexion lessons\n\nThe lessons of the Self-Reflection model, one section per task. "
    + "LM Trace adds the newest lessons of the same task to the system prompt of the Actor.\n";
  function parseLessons(md) {
    const out = [];
    let task = null;
    for (const line of String(md ?? "").split("\n")) {
      const h = /^##\s+(.+?)\s*$/.exec(line);
      if (h) { task = h[1]; continue; }
      const m = /^-\s+(.+?)\s+·\s+trial\s+(\d+)\s+·\s+([A-Z_]+)\s+·\s+(.+?)\s*$/.exec(line);
      if (task && m) out.push({ task, date: m[1], trial: +m[2], criterion: m[3], text: m[4] });
    }
    return out;
  }
  function formatLessons(list) {
    const groups = new Map();
    for (const l of list) {
      const k = taskKey(l.task);
      if (!groups.has(k)) groups.set(k, { task: oneLine(l.task), items: [] });
      groups.get(k).items.push(l);
    }
    let md = HEAD;
    for (const g of groups.values()) {
      md += `\n## ${g.task}\n\n` + g.items.map(l => `- ${l.date} · trial ${l.trial} · ${l.criterion || "NONE"} · ${oneLine(l.text)}`).join("\n") + "\n";
    }
    return md;
  }
  // The newest n lessons of a task, oldest first (the order they were written in).
  // n = 0: none (slice(-0) would give all of them).
  const lessonsFor = (list, task, n) => n > 0 ? list.filter(l => taskKey(l.task) === taskKey(task)).slice(-n) : [];
  // What the harness adds to the system prompt of the Actor.
  const lessonsBlock = lessons => !lessons.length ? "" : "# Lessons from earlier trials\n"
    + "You tried this task before and failed. Use these lessons in this trial:\n" + lessons.map(l => `- ${oneLine(l.text)}`).join("\n");

  // The task with the earlier conversation, for the Evaluator and Self-Reflection: a follow-up ("Add 15% instead") only
  // makes sense with what came before. Only the text of you and the agent: no tool calls, tool results or observations.
  function withContext(task, history) {
    const lines = (history || []).filter(m => (m.role === "user" || m.role === "assistant") && typeof m.content === "string" && m.content.trim()
      && !/^OBSERVATION:/.test(m.content)).map(m => `${m.role === "user" ? "User" : "Assistant"}: ${oneLine(m.content)}`);
    return lines.length ? `${task}\n(Earlier conversation, for context:\n${lines.join("\n")})` : String(task);
  }

  const stamp = (d = new Date()) => { const p = n => String(n).padStart(2, "0"); return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`; };

  const api = { EVAL_PROMPT, EVAL_SCHEMA, REFL_PROMPT, CRITERIA, RUBRIC, withContext, fill, slots, taskKey, oneLine, parseVerdict, parseLessons, formatLessons, lessonsFor, lessonsBlock, stamp };
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Reflexion = api;
})(typeof globalThis !== "undefined" ? globalThis : this);
