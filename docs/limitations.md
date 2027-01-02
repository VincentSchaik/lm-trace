# Limitations

These limitations come from LM Studio:

- LM Studio returns a maximum of 10 candidates for each token.
- LM Studio returns no probabilities for reasoning (thinking) tokens. LM Trace shows the reasoning as text only.
- LM Studio does not return the stop token. LM Trace adds an end marker.
- With structured output, LM Studio does not return the tokens that the schema forces, for example keys and braces.
- With structured output, the model cannot use its thinking mode. To get reasoning, put a `reasoning` field first in the schema.
- LM Studio does not return the embeddings of a chat model. The Tokenizer page reads them from the safetensors files of the model.
- The LM Studio SDK returns token IDs only. The Tokenizer page finds the text of each token from the prefixes of the input.
- The LM Studio SDK tokenizes the text without the chat template. The **Model input** section of the Trace page shows the full text with the template and its special tokens.

