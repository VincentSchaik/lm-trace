# Multi-agent

Open **Multi-agent** in the sidebar. The page is a playground for a multi-agent system with the **orchestrator-worker** pattern (also called centralized): a lead agent, the **orchestrator**, gives the work to **subagents**. Each subagent is a whole agent with its own tools, its own system prompt and its own loop. The orchestrator does not see those tools. It sees each subagent as one tool, `ask_<name>(question)`, with a description. A call to that tool starts the subagent with the question as its task, and only the subagent's answer comes back, as the tool result.

The page has three tabs: **Chat**, **Agents** and **Patterns**.

- **Chat:** the rows **Orchestrator** (its model, tools and system prompt), **Subagents** (their model, and a switch for each one), **Inference parameters** and **Harness** (Max model calls per agent). The orchestrator model is in the message box. Under each message, the trace of the orchestrator opens with each subagent run nested under its tool call: the question the subagent got, its model calls and tool calls, and the answer that went back. The stats under each message and at the bottom of the chat count the agent runs, model calls, tool calls (not the subagent calls) and tokens.
- **Agents:** one card for each agent, as the tool cards of the Tools page. A remote agent shows only what its agent card says: its Function (the description) and Skills come from the card, and you set only the card URL and the token. See [Remote agent (A2A)](#remote-agent-a2a). **Function** shows what the orchestrator sees of a subagent: the tool name and its description. **Edit** changes the name (and so the tool name), the description, the tools (the six built-in tools, or the tools of the Tools page) and the system prompt; **Done** saves, **Cancel** drops the changes, **Remove agent** removes the subagent. **+ Add subagent** adds one: **Local** (it runs in the page, with the tools and system prompt that you set) or **Remote** (it runs on another server; you give its agent card URL and a token). The orchestrator has no system prompt by default: run an example first, then edit it, click **Use example prompt** (a prompt with one worked example) and compare.
- **Patterns:** the four ways to organize agents (centralized, decentralized, hierarchical, federated), with a diagram and their good and bad points. The centralized diagram shows the agents of the page.

The default agents:

| Agent | Tools | What the orchestrator reads |
|---|---|---|
| **Math agent** | add, subtract, multiply | Ask it to add, subtract or multiply; send one calculation with all the numbers |
| **Date agent** | today, days_between | Ask it for today's date or the days between two dates; it knows today's date |
| **Web agent** | get_weather (a tool of the Tools page) | Ask it for the weather in a city now |
| **Finance agent** (remote, A2A, off by default) | Hidden: on its own server | From its agent card: crypto prices and currency conversion |

The agents are saved in your browser. **Reset agents** sets them back to the defaults. Each message starts a new run: the agents do not remember earlier messages.

Results with Qwen3 4B (Reasoning on, temperature 0, 1 run each) on 2026-12-11, with the default agents and the example prompt for the orchestrator:

| Example | Path | Answer |
|---|---|---|
| **Save €4 a day** | Date agent: `today`, `days_between` → 1,481 days. Math agent: `multiply` | €5,924 |
| **Two math steps** | Math agent: `add`, `multiply`, `subtract` | 42 |
| **Days to New Year** | Date agent two times: `today`, then `days_between` | 21 days |
| **0.5 BTC in CAD** | Before the Finance agent: Web agent `crypto_price` gives the price, then the orchestrator divides by 2 itself, against its prompt | The price × 0.5, rounded wrong by 0.01 |
| **0.5 BTC in CAD** (2026-12-12, Finance agent on, 3 runs) | Finance agent (A2A). On its server: `crypto_price` with amount 0.5 | 34,329.75 CAD in all 3 runs |

With the first version of the page (short descriptions and no system prompts), 5 runs of **Save €4 a day** were all wrong: in 3 runs the orchestrator sent its own old date (2023-10-25) to the date agent. That is the main lesson of the page: the orchestration is where most problems start. One run per example shows a path, not how often it happens; use the Evaluation page for that.

Tests for the subagent runs (a subagent tool call runs a whole agent loop, and its run nests under the call): `node --test tests/evaluate.test.js`.

Your saved examples are in `agent-prompts.json`. Git ignores this file.

### Remote agent (A2A)

A subagent can be **remote**: an agent on another server, with its own model, tools and owner. The orchestrator calls it with the [A2A protocol](https://a2a-protocol.org/latest/specification/) (version 1.0, JSON-RPC binding). MCP connects an agent to tools; A2A connects an agent to another agent. LM Trace runs one remote agent, the **Finance agent**, on its own port (8766), so for the page it is a different server.

| Side | Where | What you see |
|---|---|---|
| Owner (A2A server) | Settings › **A2A server** | Status, the agent card, the model (you can change it), the tools and the system prompt (read-only), the limits, the token, and the recent tasks with their tool calls |
| Client (orchestrator) | Multi-agent › **Agents** | Only the agent card: name, description, skills, address. Edit sets the card URL and the token |

To use it:

1. Settings › A2A server › **Generate token** (**Replace** if there is a token already). The page shows the token once: copy it. LM Trace keeps only its SHA-256 hash, in `a2a-token.json` (not in Git).
2. Multi-agent › Agents › Finance agent › **Edit**: paste the token, then **Done**. Turn the agent on.
3. Ask, for example, **0.5 BTC in CAD**.

The trace of the remote agent shows its HTTP requests, not its model calls:

1. **Discover:** `GET /.well-known/agent-card.json`. The card is public. It says where to send the task (`supportedInterfaces`) and how to authenticate (`securitySchemes`: an HTTP Bearer token).
2. **SendMessage** with `Authorization: Bearer <token>`, `A2A-Version: 1.0` and `returnImmediately: true`: the agent answers at once with a task, `TASK_STATE_SUBMITTED`.
3. **GetTask** once a second: `TASK_STATE_WORKING` (with a short status message), then a final state. The trace shows one row for each change of state.
4. The text of the task's artifact goes back to the orchestrator as the tool result.

Each row opens to show the JSON of the request and the response (the token is masked). A call without the right token gets HTTP 401. **Stop** sends `CancelTask`, so the agent stops its work too.

Inside, the Finance agent is an agent loop in `a2a_lab.py` with two tools: `crypto_price` (the Coinbase spot price; `amount` for coins, `money` for an amount of the currency) and `exchange_rate` (the [Frankfurter](https://frankfurter.dev) reference rates). The tools do the math with exact decimals. Each network hop has a limit:

| Hop | Limit |
|---|---|
| Page → agent | 10 s for each request; after 300 s the page sends `CancelTask` |
| Agent → LM Studio | 120 s and 4,096 tokens for each model call; at most 6 model calls |
| Agent → Coinbase, Frankfurter | 10 s for each request; at most 3 tries, with backoff |
| The whole task | 240 s; then the task ends as `TASK_STATE_FAILED`, with the reason |

The agent accepts calls only from localhost and from the pages of LM Trace (CORS). The tasks are kept in memory: a restart of LM Trace clears them.

Test it without the page:

```sh
curl -s http://localhost:8766/.well-known/agent-card.json
curl -s http://localhost:8766/a2a -H "Content-Type: application/json" -H "A2A-Version: 1.0" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"jsonrpc":"2.0","id":1,"method":"SendMessage","params":{"message":{"messageId":"m1","role":"ROLE_USER","parts":[{"text":"What is 250 EUR in CAD?"}]}}}'
```

Without `returnImmediately`, `SendMessage` waits until the task is done. Tests: `python -m unittest tests.test_a2a_lab`.

