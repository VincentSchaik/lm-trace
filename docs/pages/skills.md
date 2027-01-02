# Skills

Open **Skills** in the sidebar. The page is a playground for [Agent Skills](https://agentskills.io): folders of instructions that a model loads only when a task needs them. A skill is a folder with a `SKILL.md` file (YAML frontmatter with a `name` and a `description`, then instructions in Markdown) and optional files: scripts, formats and references.

LM Studio has no skills of its own, so LM Trace is the harness, as on the Tools page. The model gets more of a skill as it needs it (progressive disclosure):

1. **Discovery** · Metadata (~100 tokens, always loaded): the harness puts the name and description of each skill that is on into the system prompt, as an `<available_skills>` block in the format of `skills-ref to-prompt`.
2. **Activation** · Instructions (fewer than 5,000 tokens recommended, loaded when the skill is activated): the model calls `load_skill`, and gets the body of `SKILL.md` and the list of its files. You can also activate a skill yourself: type `/` at the start of the message and pick a skill that is on (↑ ↓, then Enter or Tab), then type your task, for example `/meeting-notes Team standup. …`. The harness puts the instructions before your message in a `<skill_content>` block, so the model does not call `load_skill` ("User-explicit activation" in the [client guide](https://agentskills.io/integrate-skills)). A skill that is already in the chat is not added again, by `/` or by `load_skill`.
3. **Execution** · Resources (as needed): files in `scripts/`, `references/`, `assets/` or any other folder. The model calls `read_skill_file` to read one, or `run_skill_script` to run a script. A script runs on your computer, so by default the page asks you before each run: **Allow** or **Deny**. The **Permissions** menu (the shield in the message box) can also deny or allow all scripts.

The page has two tabs:

- **Chat:** the same rows as on the Tools page. A **Skill** row shows each layer as it joins the context, with its tokens.
- **Skills:** each skill, with its source and an **On** switch.

![Skills: the model loads the skill Daily Standup Test, then writes the standup update from the notes](../skills.png)

## Manage your skills

On the **Skills** tab, the **⋯** menu of a skill has three commands:

- **Open** shows the files of the skill, its metadata, the tokens of each layer and the result of the validation. The icons at the top edit, download or delete the file on screen. (You cannot delete `SKILL.md`.)
- **Details** has **Try now**, which puts the example message of the skill in the message box, and **Download**, which saves the skill folder as a `.zip` file.
- **Uninstall** removes the skill. A starter skill that you uninstall does not come back until you click **Reset skills**.

**Add files.** In **Open**, click **Add files**, then drag files or folders into it (at most 1 MB for each file). **Auto** puts each file in the folder that the specification recommends. You can change each path.

| Folder | Files |
|---|---|
| `scripts/` | Code |
| `references/` | Documentation |
| `assets/` | Templates, images and data files |

**Example message.** Each skill can have an example message, to test it. Edit it in **Open**. The sparkle in the box lets the loaded model write one from the `SKILL.md`. LM Trace keeps the example; it is not part of the skill.

## Add a skill

- **Create skill** opens an editor for a new `SKILL.md`.
- **Import from GitHub** downloads a skill folder, for example from [anthropics/skills](https://github.com/anthropics/skills). An imported skill starts off, so you can read it first.
- **Let the model write one.** Use the **Create a skill** example, with Max tokens at 4,096. When an answer has a `SKILL.md` in it, **Create skill** under the answer opens the editor with that text. If you already have a skill with that name, the button is **Update skill**.

**Validation.** The page runs the checks of [`skills-ref validate`](https://github.com/agentskills/agentskills/tree/main/skills-ref), the reference library of the specification: the allowed fields, the name rules, and the length of the description. You cannot turn on a skill that is not valid. **Validate** in the editor runs the same checks before you save. Best-practice hints are shown separately.

## Starter skills

| Skill | What it shows |
|---|---|
| **meeting-notes** | The three layers: format files in `references/` and a script in `scripts/` |
| **skill-creator-lite** | A skill that makes skills: it asks you questions, writes the `SKILL.md` and checks it with a script. It is a light version of [skill-creator](https://github.com/anthropics/skills/tree/main/skills/skill-creator) |
| **release-notes** | A good skill: it follows the best practices of agentskills.io |
| **release-notes-verbose** (starts off) | A bad skill: a vague description, text that the model already knows, too many format choices, and rules hidden in a reference file |

To compare the good and the bad skill, use the **Good vs. bad skill** example. Send the message with **release-notes** on. Then turn it off, turn **release-notes-verbose** on, and send the same message again. Compare the tokens and the answers.

## Files and tests

- Page: `skills.html`, with `skill-slash.js` (the `/` command) and `skill-draft.js`. The server side: `skills_lab.py`. The starter skills are in `skill-starters/`.
- Tests (saving skills, `/` activation, skill-creator-lite, Create skill): `python3 -m unittest discover tests` and `node --test tests/*.test.js`.
