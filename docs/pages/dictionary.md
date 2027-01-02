# AI Dictionary

Open **Dictionary** in the sidebar, above Settings. Each term has a definition in plain English and a workplace example. The page uses no model, so it works without LM Studio.

- **Three views:** **3D graph** shows which terms refer to each other. **Radial tree** and **Tree** show the terms in their categories.
- **Follow the connections:** select a term to read its definition. Its connected terms stay visible. Select one of them to continue, and use the Back button of the browser to return.
- **Share a term:** the address keeps the term and the view, for example `dictionary.html?term=token&view=tree`.

## Add a term

The repository has 6 sample entries in `dictionary-corpus/`. To add a term, add a Markdown file: the file name is the term, and the folder is its category. Write `[[model]]` in the text to connect it to the term Model. The page shows the change after a reload.

To check the entries, for example for broken links:

```sh
python3 graphrag_lab.py build
```

## Export the dictionary as a website

```sh
python3 graphrag_lab.py export ~/ai-dictionary-site
```

The folder is a static site that any web server can serve. It contains only the entries with `status: ready`. Add `--drafts` to include the others.

## Files and tests

- Page: `dictionary.html`, with `dictionary.js`. `graphrag_lab.py` makes the graph from the Markdown entries. The libraries for the graph and the trees are in `vendor/`, so the page works offline.
- Tests: `python3 -m unittest tests.test_graphrag_lab` and `node --test tests/dictionary.test.js`.
