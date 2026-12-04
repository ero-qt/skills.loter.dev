---
tags: [work-loop, reuse]
plugins: ["../../../skills/work-loop", "../../../skills/design-research"]
max_turns: 25
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

Load the work-loop skill first.

The state check is done: the tree is clean, CI is green and there are no open PRs or issues. This repo doesn't use issues. You showed me the read-back for this task and I said Go.

The task: my Go CLI `deployctl` should read its settings from a TOML file instead of flags only. Do the research step and show me the PR plan.
