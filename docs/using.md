# Using LM Trace

## The message box

All pages with a prompt or a chat use the same message box. (The Evaluation page has no message box: its tasks come from a suite.) Type your text, select a model, and click the round **Send** button (↑). You can also press Enter on the chat pages, and ⌘ or Ctrl + Enter on the Trace and Tokenizer pages. While the model runs, the same button is **Stop** (■).

Click the model name in the box to open the model menu:

- **Currently loaded:** the models that LM Studio has in memory now. Click **Eject** to unload a model. LM Studio loads it again at the next request.
- **Your models:** all language models in LM Studio. The icons show what LM Studio reports for each model: tool use, vision and reasoning.
- **Embedding model** (RAG and Memory only): the model that turns text into vectors for the search.
- **Reasoning** (only for models that support it): **On** or **Off**. Off sends `reasoning_effort: "none"` in the request. LM Trace keeps the value for each model.

Hold the pointer on the model name to see the model card: the data of LM Studio and the model page on Hugging Face.

## The Trace page

1. Select an example, or type a prompt.
2. Optional: open **System prompt**, **In-context examples** or **Structured output**.
3. Select a model in the message box, and click **Send** (or press ⌘ or Ctrl + Enter).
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

