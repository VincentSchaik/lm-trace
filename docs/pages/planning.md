# Planning

Open **Planning** in the sidebar. The page is a playground for planning: how a harness turns a model that calls tools into an agent that works through a task with several steps. A task like "What is (4.6 + 6.685) × 4, and then subtract 3.14 from the result?" needs three tool calls in order, and each call needs the result of the call before it. One model call cannot do that. The harness must call the model again with each result.

The page has three tabs: **Chat**, **Reflexion** (see [Reflexion](#reflexion) below) and **Tools**.

- **Chat:** the rows **System prompt**, **Tool list**, **Planner**, **Inference parameters** and **Harness** (**Keep going** and **Max model calls**). Under each message, one card per model call reads from top to bottom: **Sent to the model** (the new messages in full, and the earlier messages closed), then the rows of the Harness, LM Studio, the Model and the Tool, then **Result**: Thought (model), Action (model) and Observation (tool).
- **Tools:** the same as the Tools tab of the Tools page. Six built-in tools come first: four math tools (**add**, **subtract**, **multiply** and **divide**) and two date tools (**today** and **days_between**). They are Python code in `server.py`. The math tools give exact decimal results, for example 4.6 + 6.685 = 11.285. The date tools use the local date of the computer, and dates as YYYY-MM-DD. The other tools are the tools of the Tools page: **Create tool**, the library, **Edit** and **Delete** change `tools.json`. The **On** switches belong to this page.

**Planner** has four options. The harness loop is the same for each option: run each tool call, send the result back, and call the model again.

| Planner | What the harness adds | How the model plans and acts | When the loop ends |
|---|---|---|---|
| **None** | Nothing | One model call, with no loop | After 1 model call: a task with several steps stays unfinished |
| **ReAct prompt** | ReAct instructions and a tool note in the system prompt; no `tools` parameter | The model writes `THOUGHT:` and `ACTION:` (JSON) as text. The harness parses them, runs the tool and sends back `OBSERVATION:` | The tool `final_answer` |
| **ReAct native** | Nothing | The model was trained for tools: its reasoning is the thought, its tool call is the action, the tool result is the observation | A reply with no tool call |
| **Plan first** | Planning instructions, and the `update_plan` tool | The model writes a plan with `update_plan`, then marks each step as it works. The harness runs `update_plan` itself and shows the plan as a checklist | All the steps are completed |

**ReAct prompt** is for models that were not trained to call tools. The instructions are in the **Planner** row, and you can edit them. **Plan first** is how coding agents like Claude Code work: a to-do list that you can see. It uses about twice the model calls of **ReAct native**: one for each tool and one for each plan update.

**Keep going** is for a reply with no tool call when the task is not finished: no `final_answer` (ReAct prompt), or open steps in the plan (Plan first). The harness adds a message that asks the model to continue. When only the last step of the plan is open, a reply with text is that step (often "Give the final answer"): the harness marks it completed and ends the loop. **Max model calls** (default 15) stops a model that never gives a final answer.

Results with Gemma 4 12B and Gemma 3 12B, temperature 0:

| Example | Planner | Model | Result |
|---|---|---|---|
| **Three steps in order** | None | Gemma 4 12B | `add` → 11.285, then the harness stops: no final answer |
| **Three steps in order** | ReAct native | Gemma 4 12B | 42, in 4 model calls |
| **Three steps in order** | ReAct prompt | Gemma 3 12B | 42, in 4 model calls: `add`, `multiply`, `subtract`, `final_answer` |
| **Change from $50** | Plan first | Gemma 4 12B | $9, in 10 model calls (ReAct native: 5) |
| **Bitcoin in 5 years** | Plan first | Gemma 4 12B | The price in CAD and its value in 5 years, in 6 model calls (turn on **crypto_price** and **future_value**) |

Gemma 4 12B does not complete the ReAct prompt format: it writes the THOUGHT, then empty thinking blocks until Max tokens, with no ACTION. Use Gemma 3 12B for ReAct prompt.

![Planning: Plan first with Gemma 4 12B. The plan has 4 steps, and the answer comes in 10 model calls](../planning.png)

Your archived chats are in `plan-chats/`, and your saved examples in `plan-prompts.json`. Git ignores them.

Tests for the planners (ReAct parsing, plan checks, the last-step rule) and the math and date tools: `node --test tests/planner.test.js` and `python3 -m unittest tests.test_math_tools`.

### Reflexion

Open the **Reflexion** tab on the Planning page. Reflexion is an option of the harness: it runs the agent of the Chat tab again, with feedback, until the answer is correct. Three model roles work together:

- **Actor:** the agent of the Chat tab, with its rows (System prompt, Tool list, Planner, Inference parameters, Harness). It does the task.
- **Evaluator:** judges the attempt. It reads the task and the trajectory (each action with its observation) and returns JSON: each of four criteria (**Faithfulness**, **Tool validity**, **Constraints**, **Task completion**) as PASS or FAIL with evidence, then the verdict. PASS is a reward of 1 and stops the loop; FAIL is 0. It uses structured output (a JSON schema) and temperature 0.
- **Self-Reflection:** only after a FAIL. It reads the trajectory and the Evaluator's audit, and writes one lesson: "I failed because… Next time, I will…".

The words: each **message** that you send with Reflexion On runs as one or more **trials**. A trial is one complete attempt by the Actor, then the Evaluator's judgement. A new trial starts only after a FAIL, up to **Max trials**.

The memory:

- **Short-term memory:** each trial starts with the earlier chat messages and the task. The steps of a failed trial do not go to the next trial: the lesson stands for them.
- **Long-term memory:** the harness saves each lesson in `reflexion-memory/lessons.md`. At the start of a trial, it adds the newest lessons of the same task (**Lessons per trial**, default 3) to the end of the Actor's system prompt. The lesson text is the only feedback that the Actor gets.

The **Reflexion** tab has the settings (Reflexion **Off** / **On**, **Max trials**, then **Evaluator**, **Self-Reflection** and **Long-term memory**, each with its own model and an editable prompt) and the **Workflow**: for each trial, one row per step in time order, with the role that does it (Long-term memory, Actor, Environment, Short-term memory, Evaluator, Self-Reflection). **Details** shows the real data: the lessons, the trajectory, the prompts and the replies. The Chat tab stays a normal chat, with one line per message ("Reflexion · PASS in trial 2").

- The Evaluator and Self-Reflection can use a larger model than the Actor.
- The Actor can ask you a question (`ask_user`): the message stops, and your answer is a new message.
- Reflexion needs a planner with a loop: with Reflexion On, **None** is greyed out.

Results (Evaluator and Self-Reflection: Gemma 4 12B):

| Message | Actor | Trials |
|---|---|---|
| "I buy 13 mugs at 4.85 each and 4 plates at 7.40 each, and I pay with a 100 bill…" | Qwen3 4B, Reasoning Off, ReAct native, temperature 0 | 1 and 2: no tool call, FAIL (Task completion). 3, with 2 lessons: 4 tool calls → 7.35, PASS |
| "I buy 17 pens at 1.35 each and 3 notebooks at 4.20 each…", with 2 saved lessons | Qwen3 4B, Reasoning Off, ReAct native, temperature 0 | 1: all 4 tool calls in one reply, a guessed 21.45 → 15.95, FAIL (Tool validity). 2, with the new lesson: 22.95 → 14.45, PASS |
| "What is my total bill?", then "It's $100 plus %15." | Gemma 4 12B, Plan first, temperature 1.0 | The Actor asks for the prices (`ask_user`). Then 15 → 115, PASS in trial 1 |

**Gemma 4 12B with Reasoning On** can loop on empty thinking blocks after a tool result (a known Gemma 4 issue). Two things help. First, Google's current chat template: in the lmstudio-community download, `tokenizer_config.json` already has it, but LM Studio reads the older `chat_template.jinja` next to it, so copy the new template into that file. Second, the recommended temperature of 1.0. At temperature 0 it can repeat one broken `update_plan` call until **Max model calls**. As a guard, the harness streams each model call and stops a reply that ends in 200 characters of empty lines.

![Reflexion: the workflow of one trial, from the memory and the Actor to the Evaluator, which says PASS](../reflexion.png)

Tests for Reflexion (prompts, verdict, criteria, the lessons file): `node --test tests/reflexion.test.js`.

