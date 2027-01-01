# Tokenizer

Open **Tokenizer** in the sidebar. The page shows the input of the model in two steps, with the real data of the selected model:

1. **Tokens:** the tokenizer cuts your text into tokens and gives each token an ID. The model receives only the list of IDs.
2. **Embeddings:** the model takes the row of each ID from its embedding table: a list of numbers. For Gemma 3 12B, the table has 262,208 rows of 3,840 numbers. These lists are the input of the first layer.

Click a token to see its whole vector. The same token always gets the same row, in any sentence: the layers of the model add the context later.

**Nearest tokens in the embedding table:** for the selected token, the 10 rows of the whole table with the highest cosine similarity. The map shows each text token with its 5 nearest rows, in 2D (PCA). The rows that the model keeps close are often the same word in other forms and languages: for ` Paris`, the nearest rows are `Paris`, ` PARIS`, ` paris`, ` París`, ` Parisian`, ` Париж` and 巴黎. Small words group together too: ` of` is near ` in`, ` to` and ` for`. The search needs numpy (the `embeddings` extra) and takes about 3 seconds for Gemma 3 12B.

The page reads the embedding table directly from the model files, because LM Studio does not return it. This works for models in safetensors (MLX) format, plain or quantized. It does not work for GGUF models yet.

## Files and tests

- Page: `embeddings.html`. It needs the `embeddings` extra (`lmstudio`, `numpy`).
- Your data, ignored by Git: `token-runs/` (archived runs) and `embed-texts.json` (saved texts).
- Tests: none yet.
