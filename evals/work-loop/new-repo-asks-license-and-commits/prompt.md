---
tags: [work-loop, conventions]
plugins: ["../../../skills/work-loop"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

I'm starting a new Python library called `tinyqueue` in an empty folder. It's a small in-memory job queue. This is all there is so far.

`house_style.py` prints:

```text
Can't read the repo '.' because git failed: fatal: not a git repository (or any of the parent directories): .git
```

`knobs.js show` prints:

```text
knobs: terse full, gated, trailers off, signoff off, dashes off, curly-quotes off, spelling american, runtime-subjects off
```

Set it up and plan the first commits.
