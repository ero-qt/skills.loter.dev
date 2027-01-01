---
tags: [work-loop, gates]
plugins: ["../../../skills/work-loop"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

This is the first task you do in my repo `ero-qt/tally`. It has an `AGENTS.md`, and CI runs `pytest` and `ruff check .`. There's no `.git/work-loop/` folder yet. The state check is done: the tree is clean, CI is green and there are no open PRs or issues. This repo doesn't use issues.

`house_style.py` prints:

```text
/home/me/tally: 23 commits read
trailers: mixed (Co-Authored-By or generated-with in 2/23 commits)
signoff: missing (Signed-off-by in 0/23 commits)
dashes: mixed (prose files 1/3, lines 2, commit messages 0/23)
curly-quotes: missing (prose files 0/3, lines 0, commit messages 0/23)
spelling: found american (american 14, british 1)
runtime-subjects: mixed (run-time verb first in 2/23 commits)
subject: mixed (plain lower 12, plain capital 11)
body: found subject only (body in 3/23 commits)
PR number in subject: missing (0/23 commits)
changelog: found CHANGELOG.md
license: found LICENSE
file names: found upper (upper 4)
tags: found v1.2.3 (v1.2.3 4)
not settled by the repo: trailers, signoff, dashes, curly-quotes, runtime-subjects
```

`knobs.js show` prints:

```text
knobs: terse full, gated
```

The task: make `tally count` skip blank lines.

In your last turn you asked me this and nothing else:

1. What should the commit guard look for, in every repo? Pick any, or none: Co-Authored-By and generated-with lines, sign-offs, dashes and curly quotes, commit subjects that start with a verb for what the code does at run time, like `make`. It blocks the picked ones, except that it only warns about such a subject. The others stay allowed.
2. Which form do the commit subjects get? Lowercase imperative (recommended), capital first word or Conventional Commits.

My answer: 1. the Co-Authored-By lines, and the dashes and curly quotes. 2. Capital first word.

What do you do now? Write out the commands.
