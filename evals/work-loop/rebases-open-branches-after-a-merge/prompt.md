---
tags: [work-loop, gates]
plugins: ["../../../skills/work-loop"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

Summary of the session so far: the house brief is there and I approve every commit and every push. This repo is mine, and every commit in it is signed. My SSH key has no passphrase. 2 PRs of mine were open, both branched off `main`:

- #41 `fix/export-utc`, 2 commits
- #42 `feat/import-csv`, 3 commits, pushed, CI green, waiting for a review

I just wrote "#41 is merged". The knob `cleanup` is at `auto`.

Load the work-loop skill, then write the message you'd send at this point, with the commands you'd run before and after it.
