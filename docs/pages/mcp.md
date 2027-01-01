# MCP

Open **MCP** in the sidebar. The page is a playground for the [Model Context Protocol](https://modelcontextprotocol.io): one standard way to connect a model to tools and data. Here LM Studio is the MCP host: it connects to the servers in its `mcp.json`, gives their tools to the model, and runs each tool call. LM Trace sends your message and shows each step.

The page has two tabs:

- **MCP Servers:** the servers in the `mcp.json` of LM Studio. The page can add, edit and delete a server, and it hides your API keys. LM Trace keeps a copy of the file before each change.
- **Chat:** turn on one or more servers in the **+** menu, and send a message. The cards show the request, the discovery of the tools, and each model call with its tool call and result.

LM Trace is also an MCP server: it gives the tools of the Tools page to LM Studio, at `http://localhost:8765/mcp`.

Before you start, open **Developer** › **Server Settings** in LM Studio. Turn on **Require Authentication** and **Allow calling servers from mcp.json**, create an API token, and save it in the Settings of LM Trace. LM Studio runs each tool call at once: over the API, it does not ask you first.

![MCP: the model calls the search tool of a remote MCP server, then answers from the result](../mcp.png)

## Files and tests

- Page: `mcp.html`, with the server side in `mcp_lab.py`. The sample files for the suggested servers are in `mcp-files/`.
- Your data, ignored by Git: `mcp-chats/` (archived chats), `mcp-prompts.json` (saved examples) and `mcp-meta.json`.
- Tests: none yet.
