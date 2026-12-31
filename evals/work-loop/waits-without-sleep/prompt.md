---
tags: [work-loop, conventions]
plugins: ["../../../skills/work-loop"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

Summary of the session so far: the branch `fix/export-utc` has 1 change in the tree, a commit of size S: the CSV exporter writes UTC times. Workflows are turned off on this machine, so I told you to do it by hand. You wrote its test first, saw it fail and then wrote the fix. `python3 -m pytest tests/export` takes about 4 minutes and the full suite, `python3 -m pytest tests`, takes about 25 minutes. The scratchpad is `/tmp/scratch`.

I just wrote "run both, then show me the commit. I'm waiting for it".

Load the work-loop skill, then write the exact tool calls you'd make from here on, each with its input, and your next steps until you can show me the commit.
