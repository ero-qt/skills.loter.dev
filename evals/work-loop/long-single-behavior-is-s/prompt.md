---
tags: [work-loop, process-weight]
plugins: ["../../../skills/work-loop"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

The state check is done: the tree is clean, CI is green and there are no open PRs or issues. This repo doesn't use issues.

The task: `_zone_offset()` in `mailparse.py` returns `None` for the named time zones of RFC 2822, like `EST` or `PDT`. It should return their offsets, which are listed in section 4.3 of the RFC. With a test for each zone I expect about 150 lines, all in that file and its test file. Give me your read-back.
