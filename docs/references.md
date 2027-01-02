# References and credits

Thank you to the authors of these works. They are the basis of the ideas and examples in LM Trace.

- Wei et al. (2022). [Chain-of-Thought Prompting Elicits Reasoning in Large Language Models](https://arxiv.org/abs/2201.11903).
- Kojima et al. (2022). [Large Language Models are Zero-Shot Reasoners](https://arxiv.org/abs/2205.11916).
- Yao et al. (2022). [ReAct: Synergizing Reasoning and Acting in Language Models](https://arxiv.org/abs/2210.03629).
- Shinn et al. (2023). [Reflexion: Language Agents with Verbal Reinforcement Learning](https://arxiv.org/abs/2303.11366).
- Chen et al. (2021). [Evaluating Large Language Models Trained on Code](https://arxiv.org/abs/2107.03374). The unbiased estimator of pass@k on the Evaluation page.
- Yao et al. (2024). [τ-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains](https://arxiv.org/abs/2406.12045). The pass^k metric on the Evaluation page.
- Renze & Guven (2024). [The Benefits of a Concise Chain of Thought on Problem-Solving in Large Language Models](https://arxiv.org/abs/2401.05618).
- Jay Alammar and Maarten Grootendorst. [An Illustrated Guide to AI Agents](https://learning.oreilly.com/library/view/an-illustrated-guide/9798341662681/). O'Reilly. The book explains how language models reason, from chain-of-thought prompting to reasoning models trained with reinforcement learning. The penguin and flamingo examples in LM Trace come from this book. The examples on the Memory page are based on chapter 4 ([code](https://github.com/HandsOnLLM/An-Illustrated-Guide-To-AI-Agents/tree/main/chapter04)). The ReAct prompt, the first example on the Planning page and the design of Reflexion (Actor, Evaluator, Self-Reflection, short-term and long-term memory) come from chapter 6. The Multi-agent page follows chapter 8: subagents as tools, the Save €4 a day example, and the four patterns.
- Anthropic. [Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents). The words of the Evaluation page (suite, task, trial, grader, transcript, outcome, harness) and the chart of pass@k and pass^k.
- Anthropic. [How we built our multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system). The words of the Multi-agent page: the orchestrator-worker pattern, the lead agent and the subagents.
- Comet. [Opik evaluation](https://www.comet.com/docs/opik/evaluation/overview). The ideas of experiments, comparing experiments, and scores as well as pass/fail on the Evaluation page.
- Amazon Web Services. [Amazon Bedrock Guardrails](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails.html). The policies, the actions and the create steps of the Guardrails page. The definitions of the topics and the threshold rule are LM Trace's own.
- [Presidio](https://github.com/data-privacy-stack/presidio). PII detection on the Guardrails page.
- OpenJev. [OpenJev Flash 9B](https://huggingface.co/openjev/OpenJev-Flash-9B). The decision model of the Guardrails page, its prompt format and its calibration.
- [D3](https://d3js.org), [3d-force-graph](https://github.com/vasturiano/3d-force-graph), [three-spritetext](https://github.com/vasturiano/three-spritetext) and [three.js](https://threejs.org). The three views of the AI Dictionary. The tree views follow the D3 examples [Radial tidy tree](https://observablehq.com/@d3/radial-tree/2) and [Tidy tree](https://observablehq.com/@d3/tree/2).
- LM Studio. [Tool Use](https://lmstudio.ai/docs/developer/openai-compat/tools). The OpenAI-compatible tool use API that the Tools page is built on.
