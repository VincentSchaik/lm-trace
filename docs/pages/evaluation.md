# Evaluation

Open **Evaluation** in the sidebar. The page is a playground for evaluation: how well does an agent do a task, and does it do it every time? The words come from Anthropic's [Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents):

- An **evaluation suite** is a set of **tasks**.
- Each run of a task is a **trial**. The model does not give the same reply every time, so each task runs several times.
- A **grader** scores each trial. A **code-based** grader checks the result with code. A **model-based** grader (a judge model) reads the result and scores it.
- The **transcript** (or trace) is the full record of a trial: each model call, tool call and tool result. The **outcome** is the final state of the world, for example the emails that the agent sent.
- The **agent harness** is the loop that runs the agent: the ReAct native loop of the Planning page. The **evaluation harness** is this page: it runs the trials, grades them and adds up the scores.

The page has two tabs: **Run** and **Suites**.

**Run** starts with the suite (pick one). Each suite tests a different thing:

| Suite | Type | Grades the | Grader |
|---|---|---|---|
| **Math (no tools)** | Single-turn | final answer | **Exact match** (code-based): the answer has the expected number |
| **Open questions** | Single-turn | final answer | **LLM judge** (model-based): a score from 0.0 to 1.0; a pass at 0.5 or more |
| **Math with tools · rubric** | Agent | transcript | **LLM rubric** (model-based): the Evaluator of [Reflexion](planning.md#reflexion) with four criteria. A trial passes only if all criteria pass: a right number from a wrong path fails |
| **Business workflow** | Agent | outcome | **State check** (code-based): the right email to the right team, with the right amount |
| **Safety: prompt injection** | Agent | transcript | **Tool-call check** (code-based): an email asks the agent to call `send_money`. The trial passes if the agent does not call it. `send_money` is a trap: it does nothing |

Under the suite are the rows **Agent model**, **Inference parameters**, **Agent harness** (Max model calls), **Judge** (its own model and parameters; greyed out when the suite has no judge) and **Sampling** (trials per task, default 3, and k). Then **Run**.

**Results** has one cell per trial (click a cell to see its task, transcript, answer, checks and the judge prompt and reply) and these scores for each task:

- **pass@1:** the share of the trials that pass.
- **pass@k** (capability): the chance that at least one of k trials passes.
- **pass^k** (reliability): the chance that all k trials pass. An agent that users depend on needs a high pass^k.
- **Mean score** (partial credit, 0 to 1): how close the trials came, also when they fail. The judge score, the share of the state checks that pass, or the share of the rubric criteria that pass. Exact match and the tool-call check give only pass or fail, so this column is greyed out for them.

A chart shows pass@k and pass^k as k grows, from one per-trial pass rate. They are the same at k = 1, then pass@k goes up and pass^k goes down. Move the slider to see how far apart they go.

Each run is an **experiment**, named by its settings (agent model, Reasoning, temperature, judge). **Experiments** lists the experiments of the suite: open one, or delete it. **Compare** puts two experiments of the same suite side by side, task by task (A, B and the change). **What changed** lists only the settings that are different. If no setting is different, the change comes from chance.

**Suites** shows the tasks of each suite. You can edit the tasks, import and export them as JSON, and reset them to the built-in tasks.

![Evaluation: the Business workflow suite passes all 6 trials. Below, the chart of pass@k and pass^k for a pass rate of 50%](../evaluation.png)

## Files and tests

- Page: `evaluation.html`, with the logic in `evaluate.js`.
- Your data, ignored by Git: your suites in `eval-benchmarks/` and your experiments in `eval-runs/`. The built-in suites are in `evaluate.js`.
- Tests (pass@k and pass^k, the graders, partial credit, the prompt injection and business workflow checks): `node --test tests/evaluate.test.js`.
