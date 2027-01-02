# Changelog

All notable changes to this project are listed here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- The AI Dictionary page: AI terms in plain English, in a 3D graph and two trees.

### Changed
- The README starts with a video of the agent loop, and shows the steps of one tool call in a diagram.
- The "Files and tests" sections of the page documents no longer list your ignored data files. `docs/setup.md` has one section about where your data is stored.
- The architecture documents show where each agent loop runs, and which features connect to the web. The Skills document has a section for each task.

### Fixed
- The security notes say that skill scripts run without a question when you select **Allow all**.
- The Multi-agent document describes **Reports to** and the patterns that the page can run.
- Smaller corrections in the setup (Windows), Tokenizer, Memory, Guardrails and message box documents.

## [0.1.0] - 2027-01-01

### Changed
- The README is now a short landing page. The detail moved to `docs/` (setup, concepts, using, one document for each page, example results, limitations, references).

### Fixed
- The security notes say where each token is kept: the Multi-agent page keeps the A2A token in the browser.
- The architecture diagrams show the direction of the MCP calls and the Tokenizer page.

### Added
- MIT `LICENSE`.
- `docs/architecture.md`, `SECURITY.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, this changelog, and issue and pull request templates.
- A CI job that checks the links and anchors of the Markdown documents (`tests/check_docs.py`).
