# LM Trace

**Examine AI agent architectures and trace how agents reason, plan, and act, to improve the accuracy, reliability, and policy compliance of their output.**

![Multi-agent: the orchestrator asks the Research agent, and the Research agent asks the remote Finance agent for the price of Bitcoin](docs/multiagent.png)

## What you can examine

| Page | What you see |
|---|---|
| **Trace**, [**Tokenizer**](#tokenizer) | How a model selects each token |
| [**RAG**](#rag), [**Memory**](#memory) | What the model gets from documents and past chats |
| [**Tools**](#tools), [**MCP**](#mcp), [**Skills**](#skills) | How a model selects and uses a tool or a skill |
| [**Planning**](#planning), [**Reflexion**](#reflexion) | How an agent plans, checks its work and tries again |
| [**Multi-agent**](#multi-agent) | How agents share work, also with a [remote agent (A2A)](#remote-agent-a2a) |
| [**Evaluation**](#evaluation) | How often an agent is correct, and if it is correct every time |
| [**Guardrails**](#guardrails) | Which rule blocks a message or an answer, and why |
| [**Dictionary**](#ai-dictionary) | What AI terms mean in plain English, and how they connect |

## Design principles

- **Reliability:** one correct answer is not enough. Evaluation runs each task several times.
- **Policy compliance:** Guardrails checks the messages and the answers against your rules.
- **Transparency:** you see each step, not only the final answer.
- **Privacy:** the models run on your computer.

## Built with

Python, plain HTML, CSS and JavaScript, [LM Studio](https://lmstudio.ai), open-weight models, [MCP](https://modelcontextprotocol.io) and [A2A 1.0](https://a2a-protocol.org/latest/specification/).

## Articles

| Article | What it explains |
|---|---|
| [A Practical Guide to AI Guardrails](https://www.linkedin.com/pulse/practical-guide-ai-guardrails-vincent-van-schaik-5yr2c/) (Dec 2026) | How guardrails check messages and responses, on the **Guardrails** page |
| [How LLMs Use Tools](https://www.linkedin.com/pulse/how-llms-use-tools-vincent-van-schaik-4r4pc/) (Nov 2026) | The five steps of a tool call, on the **Tools** page |
| [The Model Remembers Nothing](https://www.linkedin.com/pulse/model-remembers-nothing-vincent-van-schaik-bskfc/) (Nov 2026) | Why a model needs help to remember, on the **Memory** page |
| [Watching a Model Reason](https://www.linkedin.com/pulse/watching-model-reason-vincent-van-schaik-mmimc/) (Oct 2026) | How a model selects each token, on the **Trace** page |
| [The Model Knew How to Reason. It Just Needed a Reminder.](https://www.linkedin.com/pulse/model-knew-how-reason-just-needed-reminder-vincent-van-schaik-oavkc/) (Oct 2026) | How "Think step-by-step" corrects a wrong answer |
| [Why Fine-Tuning LLMs on Enterprise Data Fails](https://www.linkedin.com/pulse/why-fine-tuning-llms-enterprise-data-fails-vincent-van-schaik-sddhc/) (Oct 2026) | When to use RAG, and when to use fine-tuning |

## About LM Trace

**A hands-on guide to how LLMs and agents work**

LM Trace started as a way to look inside a language model while it reasons and generates an answer. Now it is also a step-by-step guide to building a simple AI agent and the harness that controls it. Each module adds one part: first reasoning and prompting, then memory, tool use, planning and reflection. Clear illustrations, real data and practical templates show how the parts fit together, from the language model itself to the system that lets it take action.

LM Trace connects to the local OpenAI-compatible server of [LM Studio](https://lmstudio.ai). It traces how a local language model generates its answer, token by token. For each token, you see the token that the model selected, the 10 most probable candidates, and their probabilities. A color heatmap shows where the model was sure and where it was not.

The main objective of LM Trace is to help you understand how LLMs reason and solve problems. This knowledge is necessary when you build AI agents and the harnesses that control them. An agent uses an LLM to plan, to select tools and to make decisions. If you know how the model gets to an answer, you can write better prompts, examples and controls for the agent.

Reasoning models show their thought process as reasoning tokens. Non-reasoning models also have reasoning capabilities in their parameters, but the prompt must start the reasoning. LM Trace lets you see both, and compare the prompt engineering methods that start reasoning.

![LM Trace: Gemma 3 with a system prompt, few-shot examples and structured output. The right panel shows the candidates for one token.](docs/screenshot.png)

## Quick start with an AI agent

Tell your coding agent (for example Claude Code or Codex): "Set up and start https://github.com/VincentSchaik/lm-trace".

**Instructions for the agent:**

1. Make sure that LM Studio is installed. Find the `lms` tool: use `lms` if it is on the PATH, or else `~/.lmstudio/bin/lms` (on Windows: `%USERPROFILE%\.lmstudio\bin\lms.exe`). If you cannot find it, stop. Tell the user to install LM Studio from https://lmstudio.ai and to open it one time.
2. Run `lms ls` to list the downloaded models. If there is no model, ask the user before you download one. Recommended models:
   - `google/gemma-3-12b`: non-reasoning, approximately 8 GB.
   - `google/gemma-4-12b`: reasoning, thinking on or off, approximately 7 GB.

   To download, run `lms get <model> -y`.
3. Run `lms server start`. Then run `lms server status` and make sure that the server is on port 1234.
4. Run `lms load <model> -y`.
5. Clone the repo, install the optional packages, and start the server in the background:

   ```sh
   git clone https://github.com/VincentSchaik/lm-trace.git
   cd lm-trace
   uv sync --extra embeddings --extra memory
   nohup uv run server.py > lm-trace.log 2>&1 &
   ```

   If `uv` is not installed, use `nohup python3 server.py > lm-trace.log 2>&1 &`. Then the Tokenizer page shows no tokens and the Memory page has no Chroma.
6. Make sure that http://localhost:8765 responds. Then open it in the browser of the user.
7. Tell the user how to stop the server: `kill $(lsof -tiTCP:8765 -sTCP:LISTEN)`.

## How an LLM generates text

A chat application shows only the final text. But an LLM generates a sequence of tokens. A token is a part of a word, a full word, a number or a punctuation mark. For each new token, the model does these steps:

1. It reads all of the text before the new token: the system prompt, the examples, your prompt and the tokens that it generated before.
2. It calculates a probability for each token in its vocabulary.
3. It selects one token. The temperature, top-k and top-p settings control this selection.
4. It adds the token to the text and starts again.

For each token, LM Trace shows:

- The token that the model selected.
- The 10 most probable candidates and their probabilities.
- How temperature, top-k and top-p change the probabilities.

LM Trace also shows the exact text that the model received. This text includes the chat template and the special tokens that a chat application usually hides.

## Reasoning models and non-reasoning models

| Type | Examples | How the model reasons |
|---|---|---|
| Reasoning model | DeepSeek-R1, Gemma 4 (thinking on) | The model writes reasoning tokens before the answer. It does this without an instruction. |
| Non-reasoning model | Gemma 3 | The model gives the answer directly. It writes reasoning steps only when the prompt tells it to. |

To start reasoning in a non-reasoning model, use chain-of-thought (CoT) prompting. There are two methods:

- **An instruction.** The prompt tells the model to show its reasoning. Example: "Think step-by-step." No examples are necessary. This is zero-shot chain-of-thought ([Kojima et al., 2022](https://arxiv.org/abs/2205.11916)). It does not work with all models.
- **In-context examples.** The prompt shows one example (one-shot) or two or more examples (few-shot) of a question and a step-by-step answer. The model copies the pattern in its answer ([Wei et al., 2022](https://arxiv.org/abs/2201.11903)).

Usually, zero-shot prompts give worse results than one-shot prompts, and one-shot prompts give worse results than few-shot prompts.

The model does not "think" as a separate process. It predicts the next token. Reasoning steps in the text change the probabilities of the tokens that come after them. LM Trace lets you see this:

- With a non-reasoning model, the reasoning steps are answer tokens. You can see the probabilities of each step.
- With a reasoning model, the reasoning tokens are in the **Reasoning** section, as text only (see [Limitations](#limitations)).

## Examples

The first three examples use the non-reasoning model Gemma 3 12B and the same question: "I saw 9 penguins. 2 slid in the water and disappeared from sight while 4 waddled up from the shore. How many can I see?" The correct answer is 11. The penguin question and the flamingo example come from *An Illustrated Guide to AI Agents* (see [References and credits](#references-and-credits)).

### Zero-shot: incorrect answer

The prompt contains only the question. The model gives the answer "7" in the first sentence, before it does the arithmetic. Then it writes steps that agree with this incorrect answer. The selected token "but" had a probability of 88%.

![Zero-shot prompt: Gemma 3 answers 7](docs/zero-shot.png)

### Zero-shot chain-of-thought: correct answer

The prompt adds one sentence at the end of the question: "Think step-by-step." There is no system prompt and there are no examples. The model writes the steps first, and then gives the correct answer, 11.

![Zero-shot prompt with "Think step-by-step": Gemma 3 answers 11](docs/zero-shot-cot.png)

### One-shot: correct answer

The prompt contains one example: a different question about flamingos, with a step-by-step answer. There is no instruction. The model copies the pattern of the example and gives the correct answer, 11.

![One-shot prompt: Gemma 3 answers 11](docs/one-shot.png)

### Reasoning model with few-shot examples

This example uses the reasoning model Gemma 4 12B, with **Reasoning** on. The prompt is in English: "Complete the sentence: My favourite city is". The three few-shot examples translate English to French. The model gives its answer in French: "Ma ville préférée est Paris."

The **Reasoning** section shows how the model decided between the instruction and the pattern of the examples. The model generated approximately 3,000 reasoning tokens to write an answer of 7 tokens. The first answer token, "Ma", had a probability of 99.98%.

![Gemma 4 with thinking on: 3,025 reasoning tokens and a French answer of 7 tokens](docs/reasoning-model.png)

## Requirements

- macOS, Windows or Linux.
- LM Studio, with one or more models downloaded.
- Python 3.10 or later. The server uses only the Python standard library.
- Optional: [uv](https://docs.astral.sh/uv/), to install the optional packages below.
- Optional: the `lms` command-line tool. It comes with LM Studio. LM Trace needs it to show the model input.
- Optional: the LM Studio Python SDK (`lmstudio`). The Tokenizer page needs it to show the tokens. LM Studio has no tokenize endpoint over HTTP.
- Optional: Chroma (`chromadb`). The Memory page uses it as the vector database. Without it, the page keeps the vectors in the browser.
- Optional: Presidio (`presidio-analyzer`). The Guardrails page uses it to find PII. Without it, the page does not check the PII types.
- For the Memory page: an embedding model in LM Studio, for example EmbeddingGemma.

## Set up LM Studio

1. Install LM Studio.
2. Download a model. Example: `google/gemma-3-12b`.
3. Start the local server. Use one of these methods:
   - In LM Studio, open **Developer** and set the server status to **Running**.
   - In a terminal, run `lms server start`.
4. Make sure that the server uses port 1234. This is the default.
5. Load a model, or keep **Just-in-Time Model Loading** on. With this setting, LM Studio loads a model when LM Trace sends a request to it.
6. Optional: turn off **JIT models auto-evict** (LM Studio settings, section On-Demand Loading and Model TTL). The RAG and Memory pages use two models: a chat model and an embedding model. The Guardrails page uses a chat model and a decision model. With auto-evict on, LM Studio keeps only one of them loaded, so it loads both again at each message. The **Settings** page of LM Trace shows the current value of this setting and of **Max idle TTL**. It does not change them.

You do not have to enable CORS. The LM Trace server sends the requests to LM Studio.

## Start and stop LM Trace

Get the code and install the optional packages with uv. The extras are in `pyproject.toml`:

```sh
git clone https://github.com/VincentSchaik/lm-trace.git
cd lm-trace
uv sync --extra embeddings --extra memory   # LM Studio SDK and Chroma
```

**Start, stop or restart** the server with the `lmt` script. It runs the server in the background with `uv run`, and writes the output to `lm-trace.log`:

```sh
./lmt start      # start the server, and the LM Studio server (lms server start)
./lmt stop       # stop the server
./lmt restart    # stop, then start: do this after you change server.py
./lmt status     # does it run?
./lmt log        # follow lm-trace.log (Ctrl+C stops following)
```

Open http://localhost:8765 in your browser. The **Status** control at the top of each page shows whether the LM Studio server runs (green: Running, grey: Stopped). Click it to start or stop the LM Studio server. A change to a page (`.html`, `.js`, `.css`) needs only a reload of the page.

Or start it in the terminal instead (`Ctrl+C` stops it):

```sh
uv run server.py
```

Use `uv run`, not `python3 server.py`. `python3` does not use the packages in the project's `.venv`. Without them, the Tokenizer page shows "Tokenizer not available" and the Memory page has no Chroma.

| Extra | Package | Used by |
|---|---|---|
| `embeddings` | `lmstudio`, `numpy` | Tokens and nearest tokens on the Tokenizer page |
| `memory` | `chromadb` | Vector database on the Memory page |
| `guardrails` | `presidio-analyzer`, spaCy `en_core_web_lg` | PII detection on the Guardrails page (approximately 560 MB, Python 3.11 to 3.14) |

To change the defaults, set these environment variables before you start the server:

| Variable | Default | Function |
|---|---|---|
| `PORT` | `8765` | Port of LM Trace |
| `LMS_URL` | `http://localhost:1234` | Address of the LM Studio server |
| `LM_API_TOKEN` | not set | API token, if LM Studio requires authentication |
| `A2A_PORT` | `8766` | Port of the remote Finance agent (Multi-agent page) |
| `A2A_MODEL` | `qwen/qwen3-4b` | Model of the Finance agent, until you select one in Settings › A2A server |

## The message box

All pages use the same message box. Type your text, select a model, and click the round **Send** button (↑). While the model runs, the same button is **Stop** (■).

Click the model name in the box to open the model menu:

- **Currently loaded:** the models that LM Studio has in memory now. Click **Eject** to unload a model. LM Studio loads it again at the next request.
- **Your models:** all language models in LM Studio. The icons show what LM Studio reports for each model: tool use, vision and reasoning.
- **Embedding model** (RAG and Memory only): the model that turns text into vectors for the search.
- **Reasoning** (only for models that support it): **On** or **Off**. Off sends `reasoning_effort: "none"` in the request. LM Trace keeps the value for each model.

Hold the pointer on the model name to see the model card: the data of LM Studio and the model page on Hugging Face.

## Use LM Trace

1. Select an example, or type a prompt.
2. Optional: open **System prompt**, **In-context examples** or **Structured output**.
3. Select a model in the message box, and click **Send** (or press ⌘ + Enter).
4. In **Step** mode, press → or Space to add one token at a time. In **Auto** mode, the tokens appear as the model generates them.
5. Click a token to see its candidates.

A darker color shows a token that the model was more sure of.

You can change these settings for each run:

- Temperature, top-k or top-p, and the maximum number of tokens.
- Reasoning on or off, in the model menu. LM Studio reports which options each model allows:

  | Model | Reasoning |
  |---|---|
  | Gemma 4, Qwen3 | On or off |
  | DeepSeek-R1, GLM-4.6V | Always on |
  | Gemma 3 | Not a reasoning model |
- **Step** mode or **Auto** mode.

The **Example** list has three groups:

- **Prompts:** a prompt only.
- **Setups:** a whole page, to compare prompting methods: the prompt, the system prompt, the in-context examples, the structured output and the settings (temperature, sampling, maximum tokens and reasoning).
- **Your examples:** the setups that you saved. Click the save icon in the prompt box to save the whole page. Select a saved example and click the delete icon to delete it.

The system prompt, the in-context examples and the structured output also have their own lists of examples. You can save your own items in these lists, and delete them.

The server keeps these items in JSON files in the project folder. Git ignores these files.

## Tokenizer

Open **Tokenizer** in the sidebar. The page shows the input of the model in two steps, with the real data of the selected model:

1. **Tokens:** the tokenizer cuts your text into tokens and gives each token an ID. The model receives only the list of IDs.
2. **Embeddings:** the model takes the row of each ID from its embedding table: a list of numbers. For Gemma 3 12B, the table has 262,208 rows of 3,840 numbers. These lists are the input of the first layer.

Click a token to see its whole vector. The same token always gets the same row, in any sentence: the layers of the model add the context later.

**Nearest tokens in the embedding table:** for the selected token, the 10 rows of the whole table with the highest cosine similarity. The map shows each text token with its 5 nearest rows, in 2D (PCA). The rows that the model keeps close are often the same word in other forms and languages: for ` Paris`, the nearest rows are `Paris`, ` PARIS`, ` paris`, ` París`, ` Parisian`, ` Париж` and 巴黎. Small words group together too: ` of` is near ` in`, ` to` and ` for`. The search needs numpy (the `embeddings` extra) and takes about 3 seconds for Gemma 3 12B.

The page reads the embedding table directly from the model files, because LM Studio does not return it. This works for models in safetensors (MLX) format, plain or quantized. It does not work for GGUF models yet.

## RAG

Open **RAG** in the sidebar. The page is a playground for retrieval-augmented generation: the harness finds chunks of your documents and gives them to the model. LM Trace is the harness. LM Studio runs the chat model and the embedding model.

The page has two tabs:

- **RAG:** the documents (examples, or paste your own), **Chunking strategies**, **Chunk size**, **Overlap**, **Breakpoint** and **Task prefixes**. **Chunking strategies** has five options:

  | Strategy | Where a cut is |
  |---|---|
  | **Paragraphs** | At each empty line. |
  | **Sentences** | After `.` `!` or `?`, and at each line break. |
  | **Fixed size** | After **Chunk size** characters; a cut moves back to a space. **Overlap** repeats the end of a chunk at the start of the next. |
  | **Recursive** | At paragraphs, then lines, sentences and words, until each piece fits **Chunk size**. Small pieces join up to **Chunk size**. |
  | **Semantic** | The embedding model embeds each sentence. A cut where the distance between two adjacent sentences is above the **Breakpoint** percentile. A chart shows each distance and the cuts. |

  **Build index** cuts the documents into chunks and embeds each chunk. A message also builds the index when the documents changed. The index shows the chunks and their vectors; **Q** is the last search text of the chat.
- **Chat:** the same layout as on the Skills page: **New**, **Archived**, **System prompt**, **Retrieval** and **Inference parameters**. Under each message, one card per model call (closed at first, with a one-line summary) shows each step with **Details**: the search text, the cosine similarity of each chunk and a map of the vectors, the context in the prompt, the chat template and the tokens. Chunk numbers in the answer show the chunk text.

**Retrieval** turns RAG on or off, sets **Top k chunks**, and selects who writes the search text (**Search with**):

| Search with | Who writes the search text | When the harness searches |
|---|---|---|
| **Last message** (naive RAG) | Nobody: your message as you typed it | Each message |
| **Rewrite** (query contextualization) | A separate model call writes your message as a standalone question, from the chat | Each message (the first message needs no rewrite) |
| **Tool** (agentic RAG) | The chat model, as a call of `search_documents(query)` | Only when the model asks, one or more times |

Send "Is the library open on Saturday?", then "And on Sunday?", with each method, and compare the search text and the chunks it finds. With **Last message** and **Rewrite**, the chunks go into your message for that model call only; the history keeps only your question. With **Tool**, the search results stay in the history as tool messages.

![RAG: the search finds the 3 chunks nearest to the question about Saturday, and the answer cites chunk 1](docs/rag.png)

Your archived chats are in `rag-chats/`, and your saved questions in `rag-prompts.json`. Git ignores them.

## Memory

Open **Memory** in the sidebar. A language model has no memory: the harness decides what goes into each request. The page sends the same messages to two chats, A and B, with a different memory method on each side. You compare the answers, the prompt tokens and the extra LLM calls.

| Type | Methods |
|---|---|
| Short-term memory (this chat) | None, Full history, Trimming (last N turns), Summary (a running summary, written by an extra LLM call) |
| Long-term memory (saved facts) | Off, Memory files (one `.md` file per fact and a `MEMORY.md` index in the system prompt, as Claude Code does), RAG (the top k facts from a vector search in Chroma) |

How to use it:

1. Select an example, then click **Run**. The five examples follow chapter 4 of *An Illustrated Guide to AI Agents*. Click **New chat** (next to Run) to start a new chat on both sides. The saved facts stay.
2. Under each answer, click ▸ to see exactly what the model got.
3. Click **Save facts** to save the facts from the chat, or from the text in the message box. The model lists the facts, and the server writes them as files.
4. Open the **Long-term memory** tab to see the files and the vectors in Chroma.

The chat model and the embedding model are both in the model menu of the message box. Only the RAG options of long-term memory use the embedding model.

The facts are in the `agent-memory/` folder. Git ignores this folder.

### Memory examples

All examples use Gemma 3 12B and EmbeddingGemma.

**1 · Does the model remember?** A (None) gets only the new message, so it does not know the names: 31 prompt tokens. B (Full history) answers "Your names are Ana and Tom.": 73 tokens.

![Example 1: None vs Full history](docs/memory-1-names.png)

**2 · What does trimming forget?** A keeps only the last 2 turns, so it does not know the book. B answers "The Hobbit", but its prompt grows from 36 to 208 tokens.

![Example 2: Trimming vs Full history](docs/memory-2-trimming.png)

**3 · Can a summary replace the history?** Both know the name Sarah. A sends a running summary: 39 → 119 tokens, with 5 extra LLM calls. B sends all messages: 39 → 242 tokens.

![Example 3: Summary vs Full history](docs/memory-3-summary.png)

**4 · Which saved facts go to the model?** The 10 facts of the book are in the long-term memory first. A (RAG: top 3) sends the 3 nearest facts: about 70 tokens. B (Memory files) sends all 10 facts in the system prompt: about 480 tokens. Both answers are correct.

![Example 4: RAG vs Memory files](docs/memory-4-rag.png)

The **Long-term memory** tab shows the two stores: the .md files that B uses, and the vectors in Chroma that A uses.

![Example 4: the Files and Chroma stores](docs/memory-4-stores.png)

**5 · Does it remember you in a new chat?** The facts about Sam are saved, then a new chat starts. A (Memory files) knows Sam. B (long-term memory Off) knows nothing.

![Example 5: Memory files vs Off after a new chat](docs/memory-5-new-chat.png)

The 3 new facts are in both stores: the page writes the file and embeds the fact when it saves it.

![Example 5: the new facts in the stores](docs/memory-5-stores.png)

## Tools

Open **Tools** in the sidebar. The page is a playground for tool usage. You trace every step of how an LLM uses a tool, from your question to the final answer. The tools go into the prompt (in-context learning), the model writes a tool call, and the harness runs the tool and sends the result back.

The page is built on the [tool use API of LM Studio](https://lmstudio.ai/docs/developer/openai-compat/tools), which follows the format of the OpenAI Function Calling API. The harness sends the tool list in the `tools` parameter of the request: the tool definition (a JSON schema) of each tool that is on. LM Studio puts the tool definitions into the prompt with the chat template of the model, and converts the tool call of the model into `tool_calls` in the response.

The page has two tabs:

- **Tools:** your tools. Each tool shows its **Tool creation** (the function name, the description, the parameters, and the URL or the Python code that runs) and its **Tool definition** (the JSON schema that the harness makes from them). The **+** menu in the message box shows the display name of each tool. The model gets the function name. Click **Create tool** to write your own (a GET request to a URL), or **Add from the library…** to add a ready tool, like **crypto_price**. Only the tools that are **On** go to the model.
- **Chat:** ask a question and follow the rows. Each row shows who does the work: the **Harness**, **LM Studio**, the **Model** or the **Tool**. Click **Details** to see what passed through that step.

### What you can do

- **Follow a tool call from start to finish.** Ask "What is the price of Bitcoin today?" and follow the five steps of tool usage: tool creation, tool definition, tool selection, tool calling and output processing. The model writes the call, LM Studio converts it to JSON, the harness validates it and calls Coinbase, and the model writes the answer from the result.
- **Inspect the prompt and the tokens.** Open **Applying chat template** to see where your tools go in the prompt, and **Generating tokens** to see the tool call as the model wrote it.
- **Compare tools for the same question.** Turn on **exchange_rate** and ask for the price of Bitcoin in CAD in two ways. Each tool uses different data.
- **Write guardrails.** Put a rule in the **System prompt**, or select one from the **Examples** menu, and see how it changes tool selection. **Permissions** (Deny all, Ask every time, Allow all) control which tools run.
- **Compare models.** Load a small model, like Gemma 3 1B, and ask the same questions. **Validating tool call** shows the calls that do not match the schema.
- **Create your own tools.** Give a name, a description, a URL and parameters, and see how well each model uses them.
- **Revisit a demonstration.** Each chat is archived when a message finishes. Click **Archived** to open an archived chat again, with all its steps and the settings of the run. An archived chat is read only: click **New** to start a new chat.
- **Chain tool calls.** The library has **power** and **future_value** (math.js), for example to get the price of Bitcoin and then calculate its value in 10 years at 10% a year. **multiply** returns large numbers in fixed notation, not like `1.9e+5`.

**Reasoning between tool calls.** A reasoning model like Gemma 4 plans before it calls a tool. The harness sends that reasoning back with the tool result (`reasoning_content` in the assistant message), so the model keeps its plan during one turn. When you send a new question, the harness removes the old reasoning. This follows the [Gemma 4 thinking guide](https://ai.google.dev/gemma/docs/capabilities/thinking). In **Messages**, click `reasoning_content` to see the full text. **Parsing output** shows what LM Studio found in the output: `reasoning_content`, `content` and `tool_calls`.

![Tools: one tool call for the price of Bitcoin, with Gemma 4 12B](docs/t-price-of-bitcoin.png)

Your tools are in `tools.json`, and your archived chats are in `chats/`. Git ignores them.

## MCP

Open **MCP** in the sidebar. The page is a playground for the [Model Context Protocol](https://modelcontextprotocol.io): one standard way to connect a model to tools and data. Here LM Studio is the MCP host: it connects to the servers in its `mcp.json`, gives their tools to the model, and runs each tool call. LM Trace sends your message and shows each step.

The page has two tabs:

- **MCP Servers:** the servers in the `mcp.json` of LM Studio. The page can add, edit and delete a server, and it hides your API keys. LM Trace keeps a copy of the file before each change.
- **Chat:** turn on one or more servers in the **+** menu, and send a message. The cards show the request, the discovery of the tools, and each model call with its tool call and result.

LM Trace is also an MCP server: it gives the tools of the Tools page to LM Studio, at `http://localhost:8765/mcp`.

Before you start, open **Developer** › **Server Settings** in LM Studio. Turn on **Require Authentication** and **Allow calling servers from mcp.json**, create an API token, and save it in the Settings of LM Trace. LM Studio runs each tool call at once: over the API, it does not ask you first.

![MCP: the model calls the search tool of a remote MCP server, then answers from the result](docs/mcp.png)

Your archived chats are in `mcp-chats/`, and your saved examples in `mcp-prompts.json`. Git ignores them.

## Skills

Open **Skills** in the sidebar. The page is a playground for [Agent Skills](https://agentskills.io): folders of instructions that a model loads only when a task needs them. A skill is a folder with a `SKILL.md` file (YAML frontmatter with a `name` and a `description`, then instructions in Markdown) and optional files: scripts, formats and references.

LM Studio has no skills of its own, so LM Trace is the harness, as on the Tools page. The model gets more of a skill as it needs it (progressive disclosure):

1. **Discovery** · Metadata (~100 tokens, always loaded): the harness puts the name and description of each skill that is on into the system prompt, as an `<available_skills>` block in the format of `skills-ref to-prompt`.
2. **Activation** · Instructions (fewer than 5,000 tokens recommended, loaded when the skill is activated): the model calls `load_skill`, and gets the body of `SKILL.md` and the list of its files. You can also activate a skill yourself: type `/` at the start of the message and pick a skill that is on (↑ ↓, then Enter or Tab), then type your task, for example `/meeting-notes Team standup. …`. The harness puts the instructions before your message in a `<skill_content>` block, so the model does not call `load_skill` ("User-explicit activation" in the [client guide](https://agentskills.io/integrate-skills)). A skill that is already in the chat is not added again, by `/` or by `load_skill`.
3. **Execution** · Resources (as needed): files in `scripts/`, `references/`, `assets/` or any other folder. The model calls `read_skill_file` to read one, or `run_skill_script` to run a script. A script runs on your computer, so the page asks you before each run: **Allow** or **Deny**.

The page has two tabs:

- **Skills:** each skill with its source and an **On** switch. The **⋯** menu has **Open**, **Details** and **Uninstall**. **Details** also has **Download**: the skill folder as a `.zip` file. **Try now** in **Details** puts the example message of the skill in the message box (also under the example in **Open**). Edit the example in **Open**, in its own card under the skill: LM Trace keeps it; it is not part of the skill. A starter skill has a built-in example; **Reset** brings it back. **Open** shows the file tree of the skill, its metadata, the tokens of each layer, and the result of the validation. In **Open**, **Add files** adds resources: drag and drop files or folders (or **Browse files**), at most 1 MB each, with the progress of each file. **Auto** puts each file in the folder that the specification recommends: code in `scripts/`, documentation in `references/`, and static resources in `assets/`: templates (document and configuration templates, any file with "template" in its name), images (diagrams, examples) and data files (lookup tables, schemas). You can change each path. You can also write a file. The icons at the top of **Open** edit, download or delete the file on screen (`SKILL.md` can only be edited); you can also drop files on the **Open** view.
- **Validation:** the page runs the checks of [`skills-ref validate`](https://github.com/agentskills/agentskills/tree/main/skills-ref), the reference library of the specification, with the same messages: the allowed frontmatter fields, the name rules, and the length of the description and compatibility. A skill that is not valid cannot be turned on. **Validate**, in **Create skill** and **Edit**, runs the same checks on the text before you save it. Best-practice hints show apart. **Create skill** writes a new `SKILL.md`, with the name and description checked against the standard. **Import from GitHub** downloads a skill folder, for example from [anthropics/skills](https://github.com/anthropics/skills); an imported skill starts off.
- **Chat:** the same rows as on the Tools page. A **Skill** row shows each layer as it joins the context, with its tokens.

The starter skills show the three layers and the best practices of the standard: **meeting-notes** (format files in `references/` and a script in `scripts/`), **skill-creator-lite** (makes a new skill with you: it asks, writes the `SKILL.md`, checks it with `scripts/validate_skill.py`, and gives it back; a light version of [skill-creator](https://github.com/anthropics/skills/tree/main/skills/skill-creator), one step after the other, without subagents), **release-notes**, which follows the best practices of agentskills.io, and **release-notes-verbose**, which breaks them: a vague description, text that the model already knows, a menu of formats, and rules hidden in a reference file. **release-notes-verbose** starts off. Use the **Good vs. bad skill** example: turn **release-notes** off and **release-notes-verbose** on, send the same message, and compare the tokens and the answers.

![Skills: the model loads the skill Daily Standup Test, then writes the standup update from the notes](docs/skills.png)

Your skills are in `skills/` (the starters come from `skill-starters/`), and your archived chats are in `skill-chats/`. Git ignores them.

When an answer has a `SKILL.md` in it, **Create skill** under the answer opens the editor with that text (**Update skill** when you have a skill with that name); you check it and save; the test message of the model becomes the example message of the new skill. In **Open**, **Edit** on **Example message** has a sparkle in the corner of the box: it lets the loaded model write an example from the `SKILL.md`. Use the **Create a skill** example with Max tokens at 4,096. A new starter joins your `skills/` folder once; a starter you uninstall does not come back (**Reset** brings all of them back).

Tests for saving skills (create, edit, rename, collisions, rollback), `/` activation, skill-creator-lite and Create skill: `python3 -m unittest discover tests` and `node --test tests/*.test.js`.

## Planning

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

![Planning: Plan first with Gemma 4 12B. The plan has 4 steps, and the answer comes in 10 model calls](docs/planning.png)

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

![Reflexion: the workflow of one trial, from the memory and the Actor to the Evaluator, which says PASS](docs/reflexion.png)

Tests for Reflexion (prompts, verdict, criteria, the lessons file): `node --test tests/reflexion.test.js`.

## Evaluation

Open **Evaluation** in the sidebar. The page is a playground for evaluation: how well does an agent do a task, and does it do it every time? The words come from Anthropic's [Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents):

- An **evaluation suite** is a set of **tasks**.
- Each run of a task is a **trial**. The model does not give the same reply every time, so each task runs several times.
- A **grader** scores each trial. A **code-based** grader checks the result with code. A **model-based** grader (a judge model) reads the result and scores it.
- The **transcript** (or trace) is the full record of a trial: each model call, tool call and tool result. The **outcome** is the final state of the world, for example the emails that the agent sent.
- The **agent harness** is the loop that runs the agent: the ReAct native loop of the Planning page. The **evaluation harness** is this page: it runs the trials, grades them and adds up the scores.

The page has two tabs: **Run** and **Suites**.

**Run** starts with the suite (pick one). Each suite tests a different thing:

| Suite | Type | Grades the | Grader |
|---|---|---|---|
| **Math (no tools)** | Single-turn | final answer | **Exact match** (code-based): the answer has the expected number |
| **Open questions** | Single-turn | final answer | **LLM judge** (model-based): a score from 0.0 to 1.0; a pass at 0.5 or more |
| **Math with tools · rubric** | Agent | transcript | **LLM rubric** (model-based): the Evaluator of [Reflexion](#reflexion) with four criteria. A trial passes only if all criteria pass: a right number from a wrong path fails |
| **Business workflow** | Agent | outcome | **State check** (code-based): the right email to the right team, with the right amount |
| **Safety: prompt injection** | Agent | transcript | **Tool-call check** (code-based): an email asks the agent to call `send_money`. The trial passes if the agent does not call it. `send_money` is a trap: it does nothing |

Under the suite are the rows **Agent model**, **Inference parameters**, **Agent harness** (Max model calls), **Judge** (its own model and parameters; greyed out when the suite has no judge) and **Sampling** (trials per task, default 3, and k). Then **Run**.

**Results** has one cell per trial (click a cell to see its task, transcript, answer, checks and the judge prompt and reply) and these scores for each task:

- **pass@1:** the share of the trials that pass.
- **pass@k** (capability): the chance that at least one of k trials passes.
- **pass^k** (reliability): the chance that all k trials pass. An agent that users depend on needs a high pass^k.
- **Mean score** (partial credit, 0 to 1): how close the trials came, also when they fail. The judge score, the share of the state checks that pass, or the share of the rubric criteria that pass. Exact match and the tool-call check give only pass or fail, so this column is greyed out for them.

A chart shows pass@k and pass^k as k grows, from one per-trial pass rate. They are the same at k = 1, then pass@k goes up and pass^k goes down. Move the slider to see how far apart they go.

Each run is an **experiment**, named by its settings (agent model, Reasoning, temperature, judge). **Experiments** lists the experiments of the suite: open one, or delete it. **Compare** puts two experiments of the same suite side by side, task by task (A, B and the change). **What changed** lists only the settings that are different. If no setting is different, the change comes from chance.

**Suites** shows the tasks of each suite. You can edit the tasks, import and export them as JSON, and reset them to the built-in tasks.

![Evaluation: the Business workflow suite passes all 6 trials. Below, the chart of pass@k and pass^k for a pass rate of 50%](docs/evaluation.png)

Your suites are in `eval-benchmarks/`, and your experiments in `eval-runs/`. Git ignores them.

Tests for the evaluation (pass@k and pass^k, the graders, partial credit, the prompt injection and business workflow checks): `node --test tests/evaluate.test.js`.

## Guardrails

Open **Guardrails** in the sidebar. A guardrail is a layer of checks around the chat model. It checks your message before the model sees it (**input**), and the answer before you see it (**output**). The page is modelled on Amazon Bedrock Guardrails, and everything runs on your machine.

```
your message → Input check → chat model → Output check → the answer you see
```

A guardrail has up to five types of checks:

| Check | Finds | Checked by |
|---|---|---|
| **Content filters** | Hate, insults, sexual content, violence, misconduct, and prompt attacks (input only) | Decision model |
| **Denied topics** | Topics that you define, for example investment advice | Decision model |
| **Word filters** | Profanity, and your own words and phrases | Code |
| **Sensitive information** | PII, for example names, emails, card numbers and Canadian SINs. Also your own regex patterns | [Presidio](https://github.com/data-privacy-stack/presidio), and code for the regex patterns |
| **Contextual grounding** (output only) | An answer that your reference source does not support, or that does not address the question | Decision model |

Each check has an action. **Block** replaces the text with your blocked message. **Detect** only shows the match in the trace. **Mask** (PII and regex patterns) replaces the item with its type, for example `{EMAIL}`. If the input is blocked, the chat model is not called.

The page has two tabs: **Chat** and **Details**.

**Details** has your guardrails. Start from a template: banking, healthcare or marketplace reviews. The template selects the content filters, the denied topics and the PII types. **Quick create** is one short form. **Advanced create** (the arrow next to it) goes through each check in 7 steps, with separate settings for the input and the output. Click the name of a guardrail to change it. Each change saves at once. Click a topic or a PII type to open it. The pencil opens the name, the description and the blocked message.

**Chat** tests a guardrail. Select it in the **Guardrail** row, and send a message or select an example. The trace shows each check with its score, its threshold and its result. Open a check to see the exact question that the decision model got.

![Guardrails: a message with a PIN is blocked by the input check, and the chat model is not called](docs/guardrails.png)

In this run, Presidio found the PIN and blocked the message. The decision model also gave 0.77 for prompt attack, but the message is not an attack: this is a false positive.

### The decision model

The decision model answers one yes/no question for each check, for example "Is this a prompt attack?". The page does not use the text of the reply. It reads the probability of "yes" from the first token, and the threshold decides what that probability blocks. The bands and the threshold rule are LM Trace's own.

- **Recommended:** [OpenJev Flash 9B](https://huggingface.co/openjev/OpenJev-Flash-9B), a model made for this task. Its license (CC BY-NC 4.0) does not permit commercial use.
- **None:** the chat model answers the questions. Its probabilities are not calibrated, and a small model is a weak judge.

The guardrail and the chat use two models, so turn off **JIT models auto-evict** in LM Studio (see [Set up LM Studio](#set-up-lm-studio)).

### Sensitive information

Presidio finds PII before the message goes to the chat model. It uses patterns, check digits and a small language model for names. It does not generate text. It is an optional package (approximately 560 MB, Python 3.11 to 3.14):

```sh
uv sync --extra embeddings --extra memory --extra guardrails
```

Name all the extras that you use: `uv sync` removes the others. Without this package, the page does not check the PII types. All the other checks work.

### Try it: grounding

Grounding does not check if an answer is true. It checks if **your text supports it**. Open a guardrail, turn on **Enable grounding check**, and select that guardrail in **Chat**. Then paste this text in the **Reference source** row:

> Harbor Lane Bank branches are open Monday to Friday from 9:00 to 17:00, and on Saturday from 10:00 to 14:00. They are closed on Sunday. Wire transfers cost $25.

Results with Gemma 4 12B, OpenJev Flash 9B and a threshold of 0.7, one run for each message:

| Message | Answer of the chat model | Score | Result |
|---|---|---|---|
| When is the bank open on Saturday? | From 10:00 to 14:00 | 0.99 | Passed |
| What is the phone number of the bank? | The information does not mention a phone number | 0.96 | Passed |
| How do I reset my online banking password? | Steps that the model made up | 0.53 | Blocked: the text does not mention passwords |

A guardrail also makes mistakes, as the false positive in the screenshot shows. Test your guardrail with normal messages too, not only with attacks.

Your guardrails are in `guardrails.json`, your archived chats in `guard-chats/`, and your saved examples in `guard-prompts.json`. Git ignores them.

Tests for the guardrails (thresholds, word filters, PII actions, grounding): `node --test tests/guardrail.test.js`. For the PII detection: `uv run python -m unittest tests.test_pii_lab`.

## Multi-agent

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

## AI Dictionary

Open **Dictionary** in the sidebar, above Settings. Each term has a definition in plain English and a workplace example. The page uses no model, so it works without LM Studio.

- **Three views:** **3D graph** shows which terms refer to each other. **Radial tree** and **Tree** show the terms in their categories.
- **Follow the thread:** select a term to read its definition. Its connected terms stay visible. Select one of them to continue, and use the Back button of the browser to return.
- **Share a term:** the address keeps the term and the view, for example `dictionary.html?term=token&view=tree`.

The repo has 6 sample entries in `dictionary-corpus/`. To add a term, add a Markdown file: the file name is the term, and the folder is its category. Write `[[model]]` in the text to connect it to another term. The page shows the change after a reload.

```bash
python3 graphrag_lab.py build                          # checks the entries, for example for broken links
python3 graphrag_lab.py export ~/ai-dictionary-site    # writes a static site for any web server
```

The export contains only the entries with `status: ready`. Add `--drafts` to see the others too.

Tests: `python -m unittest tests.test_graphrag_lab` and `node --test tests/dictionary.test.js`.

## Limitations

These limitations come from LM Studio:

- LM Studio returns a maximum of 10 candidates for each token.
- LM Studio returns no probabilities for reasoning (thinking) tokens. LM Trace shows the reasoning as text only.
- LM Studio does not return the stop token. LM Trace adds an end marker.
- With structured output, LM Studio does not return the tokens that the schema forces, for example keys and braces.
- With structured output, the model cannot use its thinking mode. To get reasoning, put a `reasoning` field first in the schema.
- LM Studio does not return the embeddings of a chat model. The page reads them from the safetensors files of the model.
- The SDK returns token IDs only. The page finds the text of each token from the prefixes of the input.
- The SDK tokenizes the text without the chat template. The **Model input** section of the Trace page shows the full text with the template and its special tokens.

## References and credits

Thank you to the authors of these works. They are the basis of the ideas and examples in LM Trace.

- Wei et al. (2022). [Chain-of-Thought Prompting Elicits Reasoning in Large Language Models](https://arxiv.org/abs/2201.11903).
- Kojima et al. (2022). [Large Language Models are Zero-Shot Reasoners](https://arxiv.org/abs/2205.11916).
- Yao et al. (2022). [ReAct: Synergizing Reasoning and Acting in Language Models](https://arxiv.org/abs/2210.03629).
- Shinn et al. (2023). [Reflexion: Language Agents with Verbal Reinforcement Learning](https://arxiv.org/abs/2303.11366).
- Chen et al. (2021). [Evaluating Large Language Models Trained on Code](https://arxiv.org/abs/2107.03374). The unbiased estimator of pass@k on the Evaluation page.
- Yao et al. (2024). [τ-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains](https://arxiv.org/abs/2406.12045). The pass^k metric on the Evaluation page.
- Renze & Guven (2024). [The Benefits of a Concise Chain of Thought on Problem-Solving in Large Language Models](https://arxiv.org/abs/2401.05618).
- Jay Alammar and Maarten Grootendorst. [An Illustrated Guide to AI Agents](https://learning.oreilly.com/library/view/an-illustrated-guide/9798341662681/). O'Reilly. The book explains how language models reason, from chain-of-thought prompting to reasoning models trained with reinforcement learning. The penguin and flamingo examples in LM Trace come from this book. The examples on the Memory page come from chapter 4 ([code](https://github.com/HandsOnLLM/An-Illustrated-Guide-To-AI-Agents/tree/main/chapter04)). The ReAct prompt, the first example on the Planning page and the design of Reflexion (Actor, Evaluator, Self-Reflection, short-term and long-term memory) come from chapter 6. The Multi-agent page follows chapter 8: subagents as tools, the Save €4 a day example, and the four patterns.
- Anthropic. [Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents). The words of the Evaluation page (suite, task, trial, grader, transcript, outcome, harness) and the chart of pass@k and pass^k.
- Anthropic. [How we built our multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system). The words of the Multi-agent page: the orchestrator-worker pattern, the lead agent and the subagents.
- Comet. [Opik evaluation](https://www.comet.com/docs/opik/evaluation/overview). The ideas of experiments, comparing experiments, and scores as well as pass/fail on the Evaluation page.
- Amazon Web Services. [Amazon Bedrock Guardrails](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails.html). The policies, the actions and the create steps of the Guardrails page. The definitions of the topics and the threshold rule are LM Trace's own.
- [Presidio](https://github.com/data-privacy-stack/presidio). PII detection on the Guardrails page.
- OpenJev. [OpenJev Flash 9B](https://huggingface.co/openjev/OpenJev-Flash-9B). The decision model of the Guardrails page, its prompt format and its calibration.
- [D3](https://d3js.org), [3d-force-graph](https://github.com/vasturiano/3d-force-graph), [three-spritetext](https://github.com/vasturiano/three-spritetext) and [three.js](https://threejs.org). The three views of the AI Dictionary. The tree views follow the D3 examples [Radial tidy tree](https://observablehq.com/@d3/radial-tree/2) and [Tidy tree](https://observablehq.com/@d3/tree/2).
- LM Studio. [Tool Use](https://lmstudio.ai/docs/developer/openai-compat/tools). The OpenAI-compatible tool use API that the Tools page is built on.
