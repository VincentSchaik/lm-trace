# Security policy

## Scope

LM Trace is an educational tool for one user on one computer. It is not designed to be exposed to a network or to run as a shared service.

## Report a vulnerability

Use [private vulnerability reporting](https://github.com/VincentSchaik/lm-trace/security/advisories/new) on GitHub. Do not open a public issue for a vulnerability. Give the steps to reproduce, the version or commit, and the effect. You get a reply as soon as possible. LM Trace is a personal project, so there is no guaranteed response time.

## Security model

- The server binds to `127.0.0.1` and accepts only local `Host` and `Origin` values. This protects against DNS rebinding and against other websites that call the server from your browser.
- The API token of LM Studio is kept in `lmstudio-token` (ignored by Git). Only the server uses it; the pages never receive it.
- The server stores only a SHA-256 hash of the A2A token, in `a2a-token.json` (ignored by Git). The Multi-agent page keeps the token that you paste, as plain text, in the local storage of your browser. The agent accepts calls only from localhost and from the pages of LM Trace.
- Skill scripts (`.py`, `.sh`, `.js`) run on your computer with a 60-second timeout. By default, the Skills page asks you to **Allow** or **Deny** each run. With **Allow all**, scripts run without a question. The page enforces this approval, not the server. Install only skills that you trust.
- MCP tool calls run in LM Studio without a prompt when you use the API. Turn on only MCP servers that you trust.
- User-defined tools call the URLs that you give them. The server rejects addresses on your computer and your local network.

## Out of scope

- Exposing LM Trace on a network, with a reverse proxy or with `0.0.0.0`.
- Harmful output of a local model. Guardrails is a teaching tool and it makes mistakes (see [Guardrails](docs/pages/guardrails.md)).
