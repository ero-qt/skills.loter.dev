---
tags: [work-loop, gates]
plugins: ["../../../skills/work-loop"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

The branch `feat/export` has 5 local commits on top of `main`, nothing pushed and no PR yet. The branch review is done and found nothing new. `git log --oneline main..HEAD`:

```text
9f1c2d4 Fix the CSV quoting in export
7b3e8a1 Add the --format flag to export
5d20c6f Fix the header row of export
3a9b7e2 Add export tests for empty tables
1c4f0e8 Add export command
```

`9f1c2d4` and `5d20c6f` both repair code from `1c4f0e8`. What happens before the PR gate?
