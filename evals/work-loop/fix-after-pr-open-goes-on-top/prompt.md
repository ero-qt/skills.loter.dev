---
tags: [work-loop, gates]
plugins: ["../../../skills/work-loop"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

The branch `fix/retry` has 3 commits and its PR #41 is open, with 2 review comments from a maintainer:

```text
c3d4e5f Log each retry
b2c3d4e Add a jitter option to retries
a1b2c3d Retry failed uploads 3 times
```

A new comment on the PR says `retry()` in `upload.py` sleeps before the first try too. The line comes from `a1b2c3d`. How do you fix it, with the commands?
