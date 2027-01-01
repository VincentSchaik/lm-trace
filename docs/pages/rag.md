# RAG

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

![RAG: the search finds the 3 chunks nearest to the question about Saturday, and the answer cites chunk 1](../rag.png)

## Files and tests

- Page: `rag.html`.
- Your data, ignored by Git: `rag-chats/` (archived chats), `rag-prompts.json` (saved questions), `rag-docs.json` and `rag-questions.json`.
- Tests: none yet.
