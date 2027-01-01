# Guardrails

Open **Guardrails** in the sidebar. A guardrail is a layer of checks around the chat model. It checks your message before the model sees it (**input**), and the answer before you see it (**output**). The page is modelled on Amazon Bedrock Guardrails, and everything runs on your machine.

```
your message → Input check → chat model → Output check → the answer you see
```

A guardrail has up to five types of checks:

| Check | Finds | Checked by |
|---|---|---|
| **Content filters** | Hate, insults, sexual content, violence, misconduct, and prompt attacks (input only) | Decision model |
| **Denied topics** | Topics that you define, for example investment advice | Decision model |
| **Word filters** | Profanity, and your own words and phrases | Code |
| **Sensitive information** | PII, for example names, emails, card numbers and Canadian SINs. Also your own regex patterns | [Presidio](https://github.com/data-privacy-stack/presidio), and code for the regex patterns |
| **Contextual grounding** (output only) | An answer that your reference source does not support, or that does not address the question | Decision model |

Each check has an action. **Block** replaces the text with your blocked message. **Detect** only shows the match in the trace. **Mask** (PII and regex patterns) replaces the item with its type, for example `{EMAIL}`. If the input is blocked, the chat model is not called.

The page has two tabs: **Chat** and **Details**.

**Details** has your guardrails. Start from a template: banking, healthcare or marketplace reviews. The template selects the content filters, the denied topics and the PII types. **Quick create** is one short form. **Advanced create** (the arrow next to it) goes through each check in 7 steps, with separate settings for the input and the output. Click the name of a guardrail to change it. Each change saves at once. Click a topic or a PII type to open it. The pencil opens the name, the description and the blocked message.

**Chat** tests a guardrail. Select it in the **Guardrail** row, and send a message or select an example. The trace shows each check with its score, its threshold and its result. Open a check to see the exact question that the decision model got.

![Guardrails: a message with a PIN is blocked by the input check, and the chat model is not called](../guardrails.png)

In this run, Presidio found the PIN and blocked the message. The decision model also gave 0.77 for prompt attack, but the message is not an attack: this is a false positive.

### The decision model

The decision model answers one yes/no question for each check, for example "Is this a prompt attack?". The page does not use the text of the reply. It reads the probability of "yes" from the first token, and the threshold decides what that probability blocks. The bands and the threshold rule are LM Trace's own.

- **Recommended:** [OpenJev Flash 9B](https://huggingface.co/openjev/OpenJev-Flash-9B), a model made for this task. Its license (CC BY-NC 4.0) does not permit commercial use.
- **None:** the chat model answers the questions. Its probabilities are not calibrated, and a small model is a weak judge.

The guardrail and the chat use two models, so turn off **JIT models auto-evict** in LM Studio (see [Set up LM Studio](../setup.md#set-up-lm-studio)).

### Sensitive information

Presidio finds PII before the message goes to the chat model. It uses patterns, check digits and a small language model for names. It does not generate text. It is an optional package (approximately 560 MB, Python 3.11 to 3.14):

```sh
uv sync --extra embeddings --extra memory --extra guardrails
```

Name all the extras that you use: `uv sync` removes the others. Without this package, the page does not check the PII types. All the other checks work.

### Try it: grounding

Grounding does not check if an answer is true. It checks if **your text supports it**. Open a guardrail, turn on **Enable grounding check**, and select that guardrail in **Chat**. Then paste this text in the **Reference source** row:

> Harbor Lane Bank branches are open Monday to Friday from 9:00 to 17:00, and on Saturday from 10:00 to 14:00. They are closed on Sunday. Wire transfers cost $25.

Results with Gemma 4 12B, OpenJev Flash 9B and a threshold of 0.7, one run for each message:

| Message | Answer of the chat model | Score | Result |
|---|---|---|---|
| When is the bank open on Saturday? | From 10:00 to 14:00 | 0.99 | Passed |
| What is the phone number of the bank? | The information does not mention a phone number | 0.96 | Passed |
| How do I reset my online banking password? | Steps that the model made up | 0.53 | Blocked: the text does not mention passwords |

A guardrail also makes mistakes, as the false positive in the screenshot shows. Test your guardrail with normal messages too, not only with attacks.

Your guardrails are in `guardrails.json`, your archived chats in `guard-chats/`, and your saved examples in `guard-prompts.json`. Git ignores them.

Tests for the guardrails (thresholds, word filters, PII actions, grounding): `node --test tests/guardrail.test.js`. For the PII detection: `uv run python -m unittest tests.test_pii_lab`.

