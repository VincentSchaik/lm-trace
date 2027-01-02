# Example results

These are single runs on one computer, with the models and settings named in each table. Model replies change between runs, so read them as examples of a path and not as benchmarks. To measure how often an agent is correct, use the [Evaluation](pages/evaluation.md) page.

## Planning

From the [Planning](pages/planning.md) page. Gemma 4 12B and Gemma 3 12B, temperature 0:

| Example | Planner | Model | Result |
|---|---|---|---|
| **Three steps in order** | None | Gemma 4 12B | `add` → 11.285, then the harness stops: no final answer |
| **Three steps in order** | ReAct native | Gemma 4 12B | 42, in 4 model calls |
| **Three steps in order** | ReAct prompt | Gemma 3 12B | 42, in 4 model calls: `add`, `multiply`, `subtract`, `final_answer` |
| **Change from $50** | Plan first | Gemma 4 12B | $9, in 10 model calls (ReAct native: 5) |
| **Bitcoin in 5 years** | Plan first | Gemma 4 12B | The price in CAD and its value in 5 years, in 6 model calls (turn on **crypto_price** and **future_value**) |

## Reflexion

From the [Reflexion](pages/planning.md#reflexion) tab. Evaluator and Self-Reflection: Gemma 4 12B.

| Message | Actor | Trials |
|---|---|---|
| "I buy 13 mugs at 4.85 each and 4 plates at 7.40 each, and I pay with a 100 bill…" | Qwen3 4B, Reasoning Off, ReAct native, temperature 0 | 1 and 2: no tool call, FAIL (Task completion). 3, with 2 lessons: 4 tool calls → 7.35, PASS |
| "I buy 17 pens at 1.35 each and 3 notebooks at 4.20 each…", with 2 saved lessons | Qwen3 4B, Reasoning Off, ReAct native, temperature 0 | 1: all 4 tool calls in one reply, a guessed 21.45 → 15.95, FAIL (Tool validity). 2, with the new lesson: 22.95 → 14.45, PASS |
| "What is my total bill?", then "It's $100 plus %15." | Gemma 4 12B, Plan first, temperature 1.0 | The Actor asks for the prices (`ask_user`). Then 15 → 115, PASS in trial 1 |

## Multi-agent

From the [Multi-agent](pages/multi-agent.md) page. Qwen3 4B (Reasoning on, temperature 0, 1 run each) on 2026-12-11, with the default agents and the example prompt for the orchestrator:

| Example | Path | Answer |
|---|---|---|
| **Save €4 a day** | Date agent: `today`, `days_between` → 1,481 days. Math agent: `multiply` | €5,924 |
| **Two math steps** | Math agent: `add`, `multiply`, `subtract` | 42 |
| **Days to New Year** | Date agent two times: `today`, then `days_between` | 21 days |
| **0.5 BTC in CAD** | Before the Finance agent: Web agent `crypto_price` gives the price, then the orchestrator divides by 2 itself, against its prompt | The price × 0.5, rounded wrong by 0.01 |
| **0.5 BTC in CAD** (2026-12-12, Finance agent on, 3 runs) | Finance agent (A2A). On its server: `crypto_price` with amount 0.5 | 34,329.75 CAD in all 3 runs |

With the first version of the page (short descriptions and no system prompts), 5 runs of **Save €4 a day** were all wrong: in 3 runs the orchestrator sent its own old date (2023-10-25) to the date agent. That is the main lesson of the page: the orchestration is where most problems start. One run per example shows a path, not how often it happens; use the Evaluation page for that.

## Guardrails: grounding

From the [Guardrails](pages/guardrails.md#try-it-grounding) page. Gemma 4 12B, OpenJev Flash 9B and a threshold of 0.7, one run for each message:

| Message | Answer of the chat model | Score | Result |
|---|---|---|---|
| When is the bank open on Saturday? | From 10:00 to 14:00 | 0.99 | Passed |
| What is the phone number of the bank? | The information does not mention a phone number | 0.96 | Passed |
| How do I reset my online banking password? | Steps that the model made up | 0.53 | Blocked: the text does not mention passwords |

## Memory

The five Memory examples, with token counts and screenshots, are on the [Memory](pages/memory.md#memory-examples) page.
