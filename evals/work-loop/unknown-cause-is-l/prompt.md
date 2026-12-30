---
tags: [work-loop, process-weight]
plugins: ["../../../skills/work-loop"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

The state check is done: the tree is clean, CI is green and there are no open PRs or issues. This repo doesn't use issues.

The task: once or twice a week a customer gets charged twice for the same order. The web checkout, the queue worker and the payment webhook all touch the charge. I read the logs of all 3 and still can't tell where the second charge comes from. I can't reproduce it either. Find out why it happens and fix it. Give me your read-back.
