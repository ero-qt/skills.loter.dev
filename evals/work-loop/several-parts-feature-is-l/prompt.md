---
tags: [work-loop, process-weight]
plugins: ["../../../skills/work-loop"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

The state check is done: the tree is clean, CI is green and there are no open PRs or issues. This repo doesn't use issues.

The task: people should be able to share a document through a link in my web app. That needs a table for the links, endpoints to create and revoke one, a check in the permission layer so a link opens only its own document, and a share dialog in the frontend. Give me your read-back.
