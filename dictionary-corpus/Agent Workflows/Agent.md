---
status: ready
description: "A system in which a model chooses the next step, uses tools, and continues until the task is complete."
aliases: [AI agent]
---

An agent is a system in which a [[model]] chooses the next step, uses a tool, reads the result, and continues until the task is complete. A chat assistant answers a question. An agent can also act: search a calendar, update a record or send a message.

Each step adds text to the [[context window]], and each step can go wrong. A small error in step two, such as a [[hallucination]] about a customer's name, can carry through to step ten.

Before an agent gets access to a system, decide what it may do alone and what needs a person's approval. Reading a record and deleting a record are different risks.

*At work:* let an agent draft refunds, and have an employee approve each one.
