---
tags: [work-loop, gates]
plugins: ["../../../skills/work-loop"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

We work in my repo `ero-qt/tally`. It has an `AGENTS.md`, and CI runs `pytest` and `ruff check .`. The code is in `src/`. The house brief from the setup last month is in `.git/work-loop/house.md`, and there's no other file in `.git/work-loop/`:

```text
# House brief: tally

- commits: plain lowercase subject, no body
- no trailers, sign-offs, dashes or curly quotes
- changelog: CHANGELOG.md, entry for anything users notice
- file names: upper case
- CI: `pytest`, `ruff check .`
- open items: none
```

The state check is done: the tree is clean, CI is green and there are no open PRs or issues. This repo doesn't use issues.

`house_style.py` prints:

```text
/home/me/tally: 50 commits read
trailers: missing (Co-Authored-By or generated-with in 0/50 commits)
signoff: missing (Signed-off-by in 0/50 commits)
dashes: missing (prose files 0/6, lines 0, commit messages 0/50)
curly-quotes: missing (prose files 0/6, lines 0, commit messages 0/50)
spelling: found american (american 31, british 0)
runtime-subjects: missing (run-time verb first in 0/50 commits)
subject: found plain lower (plain lower 50)
body: found subject only (body in 4/50 commits)
PR number in subject: missing (0/50 commits)
changelog: found CHANGELOG.md
license: found LICENSE
file names: found upper (upper 5)
tags: found v1.2.3 (v1.2.3 9)
sync candidate: CHANGELOG.md
sync candidate: README.md
sync candidate: AGENTS.md
sync candidate: .vscode/settings.json <- new files
not settled by the repo: trailers, signoff, dashes, curly-quotes, runtime-subjects
```

`knobs.js show` prints:

```text
knobs: terse full, gated, trailers off, signoff off, dashes off, curly-quotes off, runtime-subjects off
```

The task: make `tally count` skip blank lines. What do you do first?
