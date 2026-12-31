---
status: ready
description: "The maximum amount of text a model can read at one time, including your question, the documents and its answer."
---

A context window is the maximum amount of text that a [[model]] can read at one time. It is measured in [[token|tokens]]. Your question, the attached documents, the earlier messages and the answer must all fit in it.

Text outside the window does not exist for the model. In a long chat, many products remove or shorten the oldest messages to make room. The assistant then seems to forget an instruction that you gave an hour ago.

A larger window does not guarantee a better answer. Details in the middle of a very long text are easier to miss, so a short and relevant selection often works better than everything you have.

*At work:* an assistant ignores a rule from the start of a long chat. Start a new chat and state the rule again.
