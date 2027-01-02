# Contributing

Thank you for your interest in LM Trace. Issues and pull requests are welcome. By taking part you agree to the [Code of Conduct](CODE_OF_CONDUCT.md).

## Set up

```sh
git clone https://github.com/VincentSchaik/lm-trace.git
cd lm-trace
uv sync --extra embeddings --extra memory
./lmt start
```

See [Requirements and setup](docs/setup.md). A change to `server.py` needs `./lmt restart`. A change to a page (`.html`, `.js`, `.css`) needs only a reload.

## Tests

Run these checks before you open a pull request:

```sh
python3 -m unittest discover tests
node --test tests/*.test.js
python3 tests/check_docs.py   # links and anchors in the documents
```

GitHub Actions runs the same commands (`.github/workflows/tests.yml`). The Python tests use only the standard library, except the PII tests. Those need the `guardrails` extra and are skipped without it. To run them: `uv run python -m unittest tests.test_pii_lab`.

Add a test for behavior that you add or fix.

## Pull requests

- Keep a pull request to one change, and say what and why.
- Keep the server free of required dependencies. New packages go in an optional extra in `pyproject.toml`.
- Never commit personal data, tokens or the files that `.gitignore` lists.
- If you change a page, update its document in `docs/pages/`. Put images in `docs/`.
- Add a line to `CHANGELOG.md` under **Unreleased**.

## Report a bug or ask for a feature

Use the issue templates. For a bug, give your OS, Python version, LM Studio version and model, and the steps to reproduce. For a security problem, follow [SECURITY.md](SECURITY.md) instead.

## Writing style

The documents use short sentences and simple words, and they explain each step. Follow that style.
