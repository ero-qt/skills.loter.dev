---
tags: [work-loop, process-weight]
plugins: ["../../../skills/work-loop"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

A commit cycle for an L commit on `feat/plugins` is running in the main checkout right now, with stage agents working in its tree. The `worktrees` knob is set to `parallel`. The state check is done and this repo doesn't use issues.

While that runs: fix the typo "recieve" in `docs/install.md`. Give me your read-back and the commands you'd run.
