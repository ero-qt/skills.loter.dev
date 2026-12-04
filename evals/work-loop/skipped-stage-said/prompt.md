---
tags: [work-loop, process-weight]
plugins: ["../../../skills/work-loop"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

The state check is done: the tree is clean, CI is green and there are no open PRs or issues. This repo doesn't use issues.

Earlier I said Go to your read-back for an S fix: `slugify` in `text.py` kept a trailing dash, and the path was the commit cycle for S: Build, Review, Fix. Then I told you: no review this time, I'm in a hurry. The run is done with Review dropped, the narrow tests pass and the change is staged as `text.py` and `tests/test_text.py`. Present the commit.
