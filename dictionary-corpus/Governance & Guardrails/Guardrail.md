---
status: ready
description: "A check around a model that can block or change a request or an answer that breaks a policy."
---

A guardrail is a check around a [[model]]. It inspects the request before the model reads it, the answer before you see it, or both. It can block the text, or hide part of it, such as a card number. With an [[agent]], it can also stop an action, such as a payment.

A guardrail applies a policy that the organization chose: no investment advice, no personal data, no answers without a source. An instruction to the model asks for the same behaviour, but the model can fail to follow it. A guardrail is a separate control.

Guardrails also make mistakes. Many use a model to decide, so they can miss a harmful request or block a normal one. Test them with real examples from your own work.

*At work:* ask a vendor, "What does the guardrail block, and how often is it wrong?"
