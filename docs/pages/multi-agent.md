# Multi-agent

Open **Multi-agent** in the sidebar. The page is a playground for a multi-agent system. It starts with the **orchestrator-worker** pattern (also called centralized): a lead agent, the **orchestrator**, gives the work to **subagents**. Each subagent is a whole agent with its own tools, its own system prompt and its own loop. The orchestrator does not see those tools. It sees each subagent as one tool, `ask_<name>(question)`, with a description. A call to that tool starts the subagent with the question as its task, and only the subagent's answer comes back, as the tool result.

The page has three tabs: **Chat**, **Agents** and **Patterns**.

- **Chat:** the rows **Orchestrator** (its model, tools and system prompt), **Subagents** (their model, and a switch for each one), **Inference parameters** and **Harness** (Max model calls per agent). The orchestrator model is in the message box. Under each message, the trace of the orchestrator opens with each subagent run nested under its tool call: the question the subagent got, its model calls and tool calls, and the answer that went back. The stats under each message and at the bottom of the chat count the agent runs, model calls, tool calls (not the subagent calls) and tokens.
- **Agents:** one card for each agent.
  - **Function** shows what the orchestrator sees of a subagent: the tool name and its description.
  - **Edit** changes the name (and so the tool name), the description, the tools and the system prompt. The tools are the six built-in tools, or the tools of the Tools page. **Done** saves, **Cancel** drops the changes, and **Remove agent** removes the subagent.
  - **Reports to** sets who can ask the subagent: the orchestrator, or another local subagent. With a subagent that reports to another subagent, the system is **hierarchical**.
  - **+ Add subagent** adds a **Local** subagent (it runs in the page) or a **Remote** one (it runs on another server). See [Remote agent (A2A)](#remote-agent-a2a).
  - The orchestrator has no system prompt by default. Run an example first. Then edit the prompt, or click **Use example prompt** (a prompt with one worked example), and compare.
- **Patterns:** four ways to organize agents, with a diagram and the good and bad points of each. The page can run two of them: **centralized** (the default) and **hierarchical**. The card of the other pattern lists the changes it makes to your agents, and **Apply** makes them. The hierarchical template adds a Research agent, which directs the Web agent and the Finance agent. **Decentralized** and **federated** are diagrams only.

The default agents:

| Agent | Tools | What the orchestrator reads |
|---|---|---|
| **Math agent** | add, subtract, multiply | Ask it to add, subtract or multiply; send one calculation with all the numbers |
| **Date agent** | today, days_between | Ask it for today's date or the days between two dates; it knows today's date |
| **Web agent** | get_weather (a tool of the Tools page) | Ask it for the weather in a city now |
| **Finance agent** (remote, A2A, off by default) | Hidden: on its own server | From its agent card: crypto prices and currency conversion |

The agents are saved in your browser. **Reset agents** sets them back to the defaults. Each message starts a new run: the agents do not remember earlier messages.

Example results with Qwen3 4B and the default agents: [Example results](../results.md#multi-agent). The main lesson: the orchestration is where most problems start.

## Remote agent (A2A)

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

Without `returnImmediately`, `SendMessage` waits until the task is done, for at most 120 seconds. If the task still runs then, the reply has its current state.

## Files and tests

- Page: `multiagent.html`. The remote agent: `a2a_lab.py`.
- Tests: the subagent runs (a subagent tool call runs a whole agent loop, and its run nests under the call) with `node --test tests/evaluate.test.js`; the A2A agent with `python3 -m unittest tests.test_a2a_lab`.
