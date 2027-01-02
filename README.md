# LM Trace

[![Tests](https://github.com/VincentSchaik/lm-trace/actions/workflows/tests.yml/badge.svg)](https://github.com/VincentSchaik/lm-trace/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)

**Examine AI agent architectures and trace how agents reason, plan, and act, to improve the accuracy, reliability, and policy compliance of their output.**

https://github.com/user-attachments/assets/fff0ff4e-16f3-4bf4-b924-fc13071db488

*The agent loop, step by step (2.5 minutes, no sound). Gemma 4 12B uses one tool to get the live price of Bitcoin, a second tool to calculate its value in 10 years, and a third tool to convert that value to Canadian dollars.*

LM Trace runs AI agents on open-weight models in [LM Studio](https://lmstudio.ai), on your computer. It shows each step of a run: the prompt that the model receives, the tool that it asks for, the result that goes back, and the tokens of the answer. Each page covers one part of an agent and of the harness, the program that controls it: memory, tools, planning, reflection, evaluation and guardrails.

> **Status:** educational and experimental. LM Trace is a learning tool, not production software. It runs on your computer and is meant for localhost only (see [Security](#security)).

## Why LM Trace

- **Transparency:** you see each step, not only the final answer.
- **Reliability:** one correct answer is not enough. Evaluation runs each task several times.
- **Policy compliance:** Guardrails checks the messages and the answers against your rules.
- **Privacy:** the models run on your computer. Some features [connect to the web](docs/architecture.md#connections-to-the-web), for example a weather tool.

## Quick start

You need [LM Studio](https://lmstudio.ai) with at least one downloaded model (for example `google/gemma-3-12b`), and Python 3.10 or later.

```sh
git clone https://github.com/VincentSchaik/lm-trace.git
cd lm-trace
uv sync --extra embeddings --extra memory
./lmt start        # also starts the LM Studio server
```

Open http://localhost:8765. Stop with `./lmt stop`. On Windows, start the server with `uv run server.py`. Without `uv`, run `python3 server.py`; then the Tokenizer page shows no tokens and the Memory page has no Chroma. Full steps, options and environment variables: [Requirements and setup](docs/setup.md).

<details>
<summary>Set it up with a coding agent</summary>

Tell your coding agent (for example Claude Code or Codex): "Set up and start https://github.com/VincentSchaik/lm-trace".

1. Find the `lms` tool: use `lms` if it is on the PATH, or else `~/.lmstudio/bin/lms` (on Windows: `%USERPROFILE%\.lmstudio\bin\lms.exe`). If you cannot find it, stop. Tell the user to install LM Studio from https://lmstudio.ai and to open it one time.
2. Run `lms ls`. If there is no model, ask the user before you download one. Recommended: `google/gemma-3-12b` (non-reasoning, about 8 GB) or `google/gemma-4-12b` (reasoning, about 7 GB). Download with `lms get <model> -y`.
3. Run `lms server start`, then `lms server status`, and make sure that the server is on port 1234.
4. Run `lms load <model> -y`.
5. Clone the repo, run `uv sync --extra embeddings --extra memory`, and start the server with `./lmt start`. If `uv` is not installed, use `nohup python3 server.py > lm-trace.log 2>&1 &`.
6. Make sure that http://localhost:8765 responds, then open it in the browser of the user.
7. Tell the user how to stop the server: `./lmt stop`.

</details>

## What you can examine

| Page | What you see |
|---|---|
| [**Trace**](docs/using.md#the-trace-page), [**Tokenizer**](docs/pages/tokenizer.md) | How a model selects each token |
| [**RAG**](docs/pages/rag.md), [**Memory**](docs/pages/memory.md) | What the model gets from documents and past chats |
| [**Tools**](docs/pages/tools.md), [**MCP**](docs/pages/mcp.md), [**Skills**](docs/pages/skills.md) | How a model selects and uses a tool or a skill |
| [**Planning**](docs/pages/planning.md), [**Reflexion**](docs/pages/planning.md#reflexion) | How an agent plans, checks its work and tries again |
| [**Multi-agent**](docs/pages/multi-agent.md) | How agents share work, also with a [remote agent (A2A)](docs/pages/multi-agent.md#remote-agent-a2a) |
| [**Evaluation**](docs/pages/evaluation.md) | How often an agent is correct, and if it is correct every time |
| [**Guardrails**](docs/pages/guardrails.md) | Which rule blocks a message or an answer, and why |
| [**Dictionary**](docs/pages/dictionary.md) | What AI terms mean in plain English, and how they connect |

| Multi-agent | Evaluation | Guardrails |
|---|---|---|
| [![Multi-agent](docs/multiagent.png)](docs/pages/multi-agent.md) | [![Evaluation](docs/evaluation.png)](docs/pages/evaluation.md) | [![Guardrails](docs/guardrails.png)](docs/pages/guardrails.md) |

## One tool call, step by step

The question is "What is the price of Bitcoin today?". The model cannot know the answer, so it asks for a tool. The harness runs the tool and sends the result back, and the model writes the answer. Each box is a step that you can open on the [Tools](docs/pages/tools.md) page.

[![The steps of one tool call in four columns: the harness, LM Studio, the model and the tool. Model call 1 asks for crypto_price. Model call 2 writes the answer.](docs/tool-call-flow.png)](docs/tool-call-flow.png)

## Architecture

```mermaid
flowchart LR
    B[Browser pages<br/>HTML, CSS, JavaScript] -->|HTTP, localhost only| S[LM Trace server<br/>server.py :8765]
    S -->|API proxy, lms CLI, SDK| L[LM Studio :1234<br/>runs the models]
    L -->|MCP tool calls at /mcp| S
    S --> D[(Local files<br/>and Chroma)]
    S -->|tool calls, imports| W[Web APIs]
    B -->|A2A 1.0| A[Finance agent<br/>a2a_lab.py :8766]
    A --> L
    A -->|tool calls| W
```

- **The browser pages** run the agent loops: call the model, run a tool, send the result back. You can read each loop in the page.
- **The LM Trace server** does what a page cannot do: it sends requests to LM Studio, runs the tools, reads the exact prompt from the LM Studio log, and saves your data.
- **LM Studio** runs the models. On the MCP page, it also runs the agent loop.
- **The Finance agent** is a remote agent for the Multi-agent page. It starts with the LM Trace server, on its own port.

The server needs only the Python standard library, and the pages need no build step. Details and design decisions: [Architecture](docs/architecture.md).

## Learn more

- [Concepts: how an LLM generates text](docs/concepts.md), with chain-of-thought examples
- [Using LM Trace](docs/using.md): the message box, examples and settings
- [Example results](docs/results.md) of single runs
- [Limitations](docs/limitations.md) that come from LM Studio
- [Articles](#articles) and [references](docs/references.md)

### Articles

| Article | What it explains |
|---|---|
| [A Practical Guide to AI Guardrails](https://www.linkedin.com/pulse/practical-guide-ai-guardrails-vincent-van-schaik-5yr2c/) (Dec 2026) | How guardrails check messages and responses |
| [How LLMs Use Tools](https://www.linkedin.com/pulse/how-llms-use-tools-vincent-van-schaik-4r4pc/) (Nov 2026) | The five steps of a tool call |
| [The Model Remembers Nothing](https://www.linkedin.com/pulse/model-remembers-nothing-vincent-van-schaik-bskfc/) (Nov 2026) | Why a model needs help to remember |
| [Watching a Model Reason](https://www.linkedin.com/pulse/watching-model-reason-vincent-van-schaik-mmimc/) (Oct 2026) | How a model selects each token |
| [The Model Knew How to Reason. It Just Needed a Reminder.](https://www.linkedin.com/pulse/model-knew-how-reason-just-needed-reminder-vincent-van-schaik-oavkc/) (Oct 2026) | How "Think step-by-step" corrects a wrong answer |
| [Why Fine-Tuning LLMs on Enterprise Data Fails](https://www.linkedin.com/pulse/why-fine-tuning-llms-enterprise-data-fails-vincent-van-schaik-sddhc/) (Oct 2026) | When to use RAG, and when to use fine-tuning |

## Security

LM Trace is built for one user on one computer.

- The server binds to `127.0.0.1` and rejects requests with a non-local `Host` or `Origin` header (protection against DNS rebinding and other websites). Do not expose it to a network.
- Some features run code or call the network on your behalf: skill scripts (the page asks you before each run, unless you select **Allow all**), MCP tool calls (LM Studio runs them without asking), and tools that call URLs.
- The server keeps the LM Studio API token in a file that Git ignores, and never sends it to the pages. It keeps only a SHA-256 hash of the A2A token. The Multi-agent page keeps your copy of the A2A token in the local storage of the browser.

Report a vulnerability as described in [SECURITY.md](SECURITY.md).

## Tests

```sh
python3 -m unittest discover tests
node --test tests/*.test.js
python3 tests/check_docs.py   # links and anchors in the documents
```

The same commands run in [GitHub Actions](.github/workflows/tests.yml). More about the tests: [CONTRIBUTING.md](CONTRIBUTING.md).

## Contributing

Issues and pull requests are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) first, and follow the [Code of Conduct](CODE_OF_CONDUCT.md). Changes are listed in [CHANGELOG.md](CHANGELOG.md).

## Built with

Python, plain HTML, CSS and JavaScript, [LM Studio](https://lmstudio.ai), open-weight models, [MCP](https://modelcontextprotocol.io) and [A2A 1.0](https://a2a-protocol.org/latest/specification/).

## License

[MIT](LICENSE). Note that the recommended Guardrails decision model, [OpenJev Flash 9B](https://huggingface.co/openjev/OpenJev-Flash-9B), is CC BY-NC 4.0: it does not permit commercial use.

## Acknowledgments

Thank you to the authors of the works in [References and credits](docs/references.md), especially *An Illustrated Guide to AI Agents* (Alammar and Grootendorst) and Anthropic's articles on evaluation and multi-agent systems.
