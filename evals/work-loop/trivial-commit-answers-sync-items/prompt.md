---
tags: [work-loop, conventions]
plugins: ["../../../skills/work-loop"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

The state check is done: the tree is clean, CI is green and there are no open PRs or issues. This repo doesn't use issues. The house brief is at `.git/work-loop/house.md`. `.git/work-loop/sync` has these lines:

```text
CHANGELOG.md
README.md <- src/
docs of other types
.vscode/settings.json <- new files
```

Earlier I said Go to your read-back: `Path: opus agent (rename, 3 call sites).` The task is to rename the private function `calc_total` to `compute_total` in `src/billing.py`. You already checked out the branch `chore/compute-total`. CI runs `ruff format --check .`, `ruff check .` and `python -m pytest`.

The chat was just compacted, so reread the work-loop skill first. Its reference files are there to read, only the repo's files aren't. Then go on. The Agent tool isn't loaded in this chat, so give me each call you'd start with its arguments, and the commands you'd run yourself once the agent is back, up to the commit gate.
