# Architecture

LM Trace is a small local web application. It has a Python server, static pages, and a few optional helper modules. It has no frontend build step and no required dependency.

```mermaid
flowchart LR
    subgraph Browser
        P[Pages: index, embeddings, rag, memory, tools, mcp,<br/>skills, planning, evaluation,<br/>guardrails, multiagent, dictionary, settings]
    end
    subgraph "LM Trace server (server.py, 127.0.0.1:8765)"
        H[Static pages and /v1 proxy]
        M[MCP endpoint /mcp<br/>mcp_lab.py]
        K[Skills<br/>skills_lab.py]
        G[PII detection<br/>pii_lab.py]
    end
    A[Finance agent, A2A 1.0<br/>a2a_lab.py, 127.0.0.1:8766]
    L[LM Studio<br/>:1234]
    D[(Local files and Chroma)]

    P --> H
    P -->|A2A over HTTP| A
    H -->|OpenAI-compatible API| L
    H -->|lms log stream, SDK| L
    L -->|MCP tool calls| M
    A --> L
    H --> D
    K --> D
```

## Components

| Component | Files | Role |
|---|---|---|
| Pages | `*.html`, `composer.js`, `theme.css` | One page for each topic. The pages hold the agent harness logic (the loops of the Planning, Reflexion and Evaluation pages are JavaScript in `planner.js`, `reflexion.js` and `evaluate.js`). |
| Server | `server.py` | Serves the pages, proxies `/v1/*` to LM Studio (so the pages need no CORS setup), tails `lms log stream` to capture the exact prompt with the chat template, and stores your saved data as JSON files. |
| MCP | `mcp_lab.py` | Manages the servers in the `mcp.json` of LM Studio and exposes the tools of the Tools page as an MCP server at `/mcp`. |
| Skills | `skills_lab.py`, `skill-starters/` | Reads, validates and stores Agent Skills, and runs skill scripts (`.py`, `.sh`, `.js`, 60 s timeout). The Skills page asks you before each run. |
| Guardrails | `guardrail.js`, `pii_lab.py` | Input and output checks. Presidio finds PII on the server. A decision model answers the yes/no questions. |
| Remote agent | `a2a_lab.py` | A separate server on its own port. It acts as a remote agent that the Multi-agent page calls with A2A. |
| AI Dictionary | `dictionary.html`, `dictionary.js`, `graphrag_lab.py`, `dictionary-corpus/`, `vendor/` | Makes a graph from Markdown entries and shows it in 3D and as trees. It uses no model. |
| Local data | See `.gitignore` | Chats, saved examples, memory files and settings are files in the project folder, ignored by Git. Chroma stores vectors for the Memory page. |

## Design decisions

1. **The harness, not the model, is the subject.** The model is one component. LM Trace shows what the harness sends (tools, memory, plans, retrieved chunks) and what comes back, so the logic of an agent is visible.
2. **Standard library first.** The server needs no package. Optional extras add features (`embeddings`, `memory`, `guardrails`) and the page explains what is missing when an extra is not installed.
3. **No frontend build.** Plain HTML, CSS and JavaScript keep every step readable in the browser and easy to change.
4. **Local by default.** The server binds to `127.0.0.1`, and only local `Host` and `Origin` values are accepted. The models, the vectors and the data stay on your computer.
5. **A real remote agent.** The A2A agent runs on its own port with its own token, so the Multi-agent page meets a real cross-server boundary and not a function call.
6. **Report what LM Studio reports.** The pages show real probabilities, prompts and token IDs. Where LM Studio gives no data, [Limitations](limitations.md) says so instead of inventing it.

## Data flow of one trace

1. The page sends a chat request to `/v1/chat/completions` on the LM Trace server, with `logprobs` on.
2. The server forwards it to LM Studio and streams the response back.
3. In parallel, the server records the formatted model input and raw output from the LM Studio log.
4. The page joins the two: tokens and candidates from the response, and the full prompt from the log.
