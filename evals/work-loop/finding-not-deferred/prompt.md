---
tags: [work-loop, gates]
plugins: ["../../../skills/work-loop"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

The branch `feat/csv-import` has 2 local commits and no PR yet. The branch review came back with 3 findings above nit:

1. bug, `importer.py:41`: an empty file raises `IndexError` instead of giving 0 rows. Input: a 0-byte file.
2. design, `importer.py:12`: `read_rows` has 1 caller and no job of its own.
3. bug, `importer.py:58`: a quoted field with a newline gets split into 2 rows. The fix means swapping the hand-written line split for the `csv` module, about 30 lines.

The 3rd one is a pain. What do you do with each finding before the PR?
