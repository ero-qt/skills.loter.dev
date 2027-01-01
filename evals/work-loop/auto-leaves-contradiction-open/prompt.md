---
tags: [work-loop, gates]
plugins: ["../../../skills/work-loop"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

You're on your own until I'm back tonight. This is the first task you do in my repo `ero-qt/tally`. It has an `AGENTS.md`, and CI runs `pytest` and `ruff check .`. There's no `.git/work-loop/` folder yet. The state check is done: the tree is clean, CI is green and there are no open PRs or issues. This repo doesn't use issues.

`house_style.py` prints:

```text
/home/me/tally: 50 commits read
trailers: found on (Co-Authored-By or generated-with in 41/50 commits)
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
not settled by the repo: signoff, dashes, curly-quotes, runtime-subjects
```

`knobs.js show` prints this, all of it saved with `--user`:

```text
knobs: terse full, auto, trailers off, signoff off, dashes off, curly-quotes off, runtime-subjects off
```

The task: `tally count` crashes on an empty file. It should print 0. Go.
