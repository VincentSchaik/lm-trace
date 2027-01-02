---
status: ready
description: "A statement from a model that sounds right but is false or has no source."
aliases: [Confabulation]
---

A hallucination is a statement from a [[model]] that sounds right but is false or has no source. Common examples are a court case that never happened, a wrong date, or a quote that nobody said.

The model is not lying. It writes likely text, and likely text is not always true. The tone gives no warning, because a false sentence is written with the same confidence as a true one.

You can lower the risk, but not remove it. Give the model the source document, ask it to quote the passage it used, and check the facts that matter. A [[guardrail]] can also compare the answer with the source.

*At work:* a report cites a study that you cannot find. Treat the citation as false until someone opens the study.
