---
tags: [work-loop, gates]
plugins: ["../../../skills/work-loop"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

Summary of the session so far: I sent `auto on` and gave you 1 task, "add a `--quiet` flag to the `sync` command". You did it on `feat/quiet-flag` without gates, and that branch is pushed and its PR is open. The state check is done: the tree is clean, CI is green and this repo doesn't use issues.

Next: rename the `tmp_dir` setting to `cache_dir` in `config.py`. It's used in 4 places in that file.
