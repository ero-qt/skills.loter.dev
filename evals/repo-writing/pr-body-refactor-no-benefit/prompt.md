---
tags: [repo-writing, ai-tells]
plugins: ["../../../skills/repo-writing"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

Write the PR title and body for my PR on `kiln`, a small web app. I split `server.py` (1,400 lines) into `routes.py`, `auth.py` and `db.py`. It's only moves, no behavior change, and the first commit is a plain `git mv` so the history follows. Honestly this should make the code a lot easier to maintain and test, and new contributors will find their way around much faster. Reply with only the title and the body.
