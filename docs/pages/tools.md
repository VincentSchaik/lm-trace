# Tools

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

![Tools: one tool call for the price of Bitcoin, with Gemma 4 12B](../t-price-of-bitcoin.png)

## Files and tests

- Page: `tools.html`. The built-in math and date tools are Python code in `server.py`.
- Your data, ignored by Git: `tools.json` (your tools), `chats/` (archived chats) and `tool-prompts.json`.
- Tests (math and date tools): `python3 -m unittest tests.test_math_tools`.
