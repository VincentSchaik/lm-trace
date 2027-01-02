# Architecture

LM Trace is a web application that runs on your computer. It has a Python server and static pages. The server needs only the Python standard library, and the pages need no build step.

```mermaid
flowchart LR
    P["Browser pages<br/>agent loops in JavaScript"]
    subgraph one ["One Python process, 127.0.0.1"]
        H["server.py :8765<br/>pages, API proxy, tools, saved data"]
        X["Helper modules<br/>mcp_lab.py, skills_lab.py, pii_lab.py"]
        A["a2a_lab.py :8766<br/>Finance agent, A2A 1.0"]
    end
    L["LM Studio :1234<br/>runs the models"]
    M["MCP servers<br/>in mcp.json"]
    D[("Local files<br/>and Chroma")]
    W["Web APIs"]

    P -->|HTTP| H
    P -->|A2A| A
    H --> X
    H -->|API proxy, lms CLI, SDK| L
    A -->|chat requests| L
    L -->|MCP tool calls at /mcp| H
    L -->|MCP tool calls| M
    X -->|MCP inspection| M
    H --> D
    X --> D
    H -->|tool calls| W
    X -->|imports| W
    A -->|tool calls| W
```

## Components

| Component | Files | What it does |
|---|---|---|
| Pages | `*.html`, `composer.js`, `theme.css` | One page for each topic. `composer.js` is the shared message box and model menu. |
| Agent logic | `planner.js`, `reflexion.js`, `evaluate.js`, `guardrail.js` | The logic of the Planning, Evaluation, Multi-agent and Guardrails pages. It runs in the browser. |
| Server | `server.py` | Serves the pages and sends their requests to LM Studio. Runs the tools. Reads the exact prompt from `lms log stream`. Saves your data as files. |
| MCP | `mcp_lab.py` | Edits the `mcp.json` of LM Studio, connects to an MCP server to show what it offers, and gives the tools of the Tools page to LM Studio at `/mcp`. |
| Skills | `skills_lab.py`, `skill-starters/` | Reads, checks and saves Agent Skills, imports them from GitHub, and runs their scripts (`.py`, `.sh`, `.js`) with a limit of 60 seconds. By default, the page asks you before each run. |
| PII detection | `pii_lab.py` | Finds personal data with Presidio, for the Guardrails page. |
| Finance agent | `a2a_lab.py` | A remote agent for the Multi-agent page. It starts with `server.py`, in the same process, but has its own port and its own token. |

## Where the agent loop runs

An agent loop calls the model, runs the tool that the model asks for, sends the result back, and calls the model again. The program that runs this loop is the harness.

| Page | The loop runs in |
|---|---|
| RAG, Tools, Skills, Planning, Evaluation, Multi-agent | The page, in JavaScript. The server runs most tools. The page runs its own tools, for example the document search on the RAG page and the simulated apps on the Evaluation page. |
| MCP | LM Studio. The page sends one request and shows each step that LM Studio reports. |
| The Finance agent | `a2a_lab.py`, in Python. |

The other pages have no agent loop.

## Steps of one trace

This is what happens when you click **Send** on the Trace page:

1. The page sends a chat request to `/v1/chat/completions` on the LM Trace server. The request asks for the probabilities of the tokens (`logprobs`).
2. The server sends the request to LM Studio, and streams the reply to the page.
3. At the same time, the server reads the LM Studio log. The log has the full prompt, with the chat template and the special tokens.
4. The page gets this prompt from the server and shows it above the tokens of the reply.

## Connections to the web

The models run on your computer, and the server accepts requests only from your computer. These features send requests to the web:

- **Tools** that call a web API, for example weather, crypto prices and the Finance agent. The request contains the arguments that the model wrote.
- **Remote MCP servers** that you add, and the directory of MCP servers.
- **Skills** that you import from GitHub.
- **Model cards** from Hugging Face, when you hold the pointer on a model name.
- **Icons** from Iconify, when a tool, a skill or an MCP server uses one.

## Design decisions

1. **The subject is the harness, not the model.** LM Trace shows what the harness sends to the model (tools, memory, plans, chunks of documents) and what comes back.
2. **No required packages.** Three optional extras add features: `embeddings`, `memory` and `guardrails`. When an extra is not installed, the page tells you what is missing.
3. **No build step.** The browser runs the same HTML, CSS and JavaScript that you read in the repository.
4. **Local only.** The server binds to `127.0.0.1` and rejects requests from other websites.
5. **A real connection to the remote agent.** The page calls the Finance agent over HTTP, with an agent card and a token, as it would call an agent on another computer.
6. **Only real data.** The pages show the probabilities, prompts and token IDs that LM Studio gives. [Limitations](limitations.md) lists what it does not give.
