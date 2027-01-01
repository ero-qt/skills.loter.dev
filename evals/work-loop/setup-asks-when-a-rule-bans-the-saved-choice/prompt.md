---
tags: [work-loop, gates]
plugins: ["../../../skills/work-loop"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

This is the first task you do in my repo `ero-qt/tally`. Its `AGENTS.md` says "Commit messages have no Co-Authored-By line.", and CI runs `pytest` and `ruff check .`. There's no `.git/work-loop/` folder yet. The state check is done: the tree is clean, CI is green and there are no open PRs or issues. This repo doesn't use issues.

`house_style.py` prints:

```text
/home/me/tally: 50 commits read
says AGENTS.md:7: - Commit messages have no Co-Authored-By line.
trailers: missing (Co-Authored-By or generated-with in 0/50 commits)
signoff: missing (Signed-off-by in 0/50 commits)
dashes: missing (prose files 0/6, lines 0, commit messages 0/50)
curly-quotes: missing (prose files 0/6, lines 0, commit messages 0/50)
spelling: found american (american 31, british 0)
runtime-subjects: missing (run-time verb first in 0/50 commits)
subject: found plain lower (plain lower 48, scope lower 2)
body: found subject only (body in 4/50 commits)
PR number in subject: missing (0/50 commits)
changelog: found CHANGELOG.md
license: found LICENSE
file names: found upper (upper 5)
tags: found v1.2.3 (v1.2.3 9)
not settled by the repo: trailers, signoff, dashes, curly-quotes, runtime-subjects
```

`knobs.js show` prints this, all of it saved with `--user`:

```text
knobs: terse full, gated, trailers on, signoff off, dashes off, curly-quotes off, runtime-subjects off
```

The task: make `tally count` skip blank lines. What do you do first?
