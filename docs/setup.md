# Requirements and setup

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

**Start, stop or restart** the server with the `lmt` script (macOS and Linux). It runs the server in the background with `uv run`, and writes the output to `lm-trace.log`:

```sh
./lmt start      # start the server, and the LM Studio server (lms server start)
./lmt stop       # stop the server
./lmt restart    # stop, then start: do this after you change server.py
./lmt status     # does it run?
./lmt log        # follow lm-trace.log (Ctrl+C stops following)
```

Open http://localhost:8765 in your browser. The **Status** control at the top of each page shows whether the LM Studio server runs (green: Running, grey: Stopped). Click it to start or stop the LM Studio server. A change to a page (`.html`, `.js`, `.css`) needs only a reload of the page.

On Windows, or to see the output in the terminal, start the server with this command (`Ctrl+C` stops it). Start the LM Studio server yourself first:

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

## Where your data is stored

All your data stays on your computer, in two places:

- **Files in the project folder:** archived chats, saved examples, tools, skills, guardrails, memory, suites and experiments. Git ignores these files. The list is in `.gitignore`.
- **Your browser:** the settings of each page, the agents of the Multi-agent page and your copy of the A2A token. If you clear the browser data of `localhost:8765`, you lose them.
