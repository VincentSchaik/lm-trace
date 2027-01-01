# Memory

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


### Memory examples

All examples use Gemma 3 12B and EmbeddingGemma.

**1 · Does the model remember?** A (None) gets only the new message, so it does not know the names: 31 prompt tokens. B (Full history) answers "Your names are Ana and Tom.": 73 tokens.

![Example 1: None vs Full history](../memory-1-names.png)

**2 · What does trimming forget?** A keeps only the last 2 turns, so it does not know the book. B answers "The Hobbit", but its prompt grows from 36 to 208 tokens.

![Example 2: Trimming vs Full history](../memory-2-trimming.png)

**3 · Can a summary replace the history?** Both know the name Sarah. A sends a running summary: 39 → 119 tokens, with 5 extra LLM calls. B sends all messages: 39 → 242 tokens.

![Example 3: Summary vs Full history](../memory-3-summary.png)

**4 · Which saved facts go to the model?** The 10 facts of the book are in the long-term memory first. A (RAG: top 3) sends the 3 nearest facts: about 70 tokens. B (Memory files) sends all 10 facts in the system prompt: about 480 tokens. Both answers are correct.

![Example 4: RAG vs Memory files](../memory-4-rag.png)

The **Long-term memory** tab shows the two stores: the .md files that B uses, and the vectors in Chroma that A uses.

![Example 4: the Files and Chroma stores](../memory-4-stores.png)

**5 · Does it remember you in a new chat?** The facts about Sam are saved, then a new chat starts. A (Memory files) knows Sam. B (long-term memory Off) knows nothing.

![Example 5: Memory files vs Off after a new chat](../memory-5-new-chat.png)

The 3 new facts are in both stores: the page writes the file and embeds the fact when it saves it.

![Example 5: the new facts in the stores](../memory-5-stores.png)

## Files and tests

- Page: `memory.html`.
- Your data, ignored by Git: the facts in `agent-memory/` (one `.md` file for each fact and a `MEMORY.md` index), and their vectors in `agent-memory/chroma/` (with the `memory` extra).
- Tests: none yet.
