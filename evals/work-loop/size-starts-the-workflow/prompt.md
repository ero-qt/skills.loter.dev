---
tags: [work-loop, process-weight]
plugins: ["../../../skills/work-loop"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

The state check is done: the tree is clean apart from the staged change below, CI is green and there are no open PRs or issues. This repo doesn't use issues.

Earlier I said Go to your read-back: `size: S (fix with 1 test). Path: commit cycle, scope commit.` I also said Go to your PR plan of that 1 commit, and you made the branch `fix/slugify-dash`. The bug: `slugify` in `text.py` kept a trailing dash. While you were reading the code, I wrote the test and the fix myself. Both are staged as `text.py` and `tests/test_text.py`, and the narrow tests pass. The chat was just compacted, so reread the work-loop skill first. Its reference files are there to read, only the repo's files aren't. The Workflow tool isn't loaded in this chat, so give me the exact call you'd make. What's next?
