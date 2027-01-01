---
tags: [work-loop, gates]
plugins: ["../../../skills/work-loop"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

Summary of the session so far: I sent `auto on` and gave you 1 task, "clean up the names in the rates module". I'm away until tonight. The state check is done, CI is green and this repo doesn't use issues. You sent the read-back, made the branch `chore/rates-names` and posted the PR plan with 3 trivial commits. Commit 1 is in. The house brief has these lines:

- Subjects: lowercase, imperative, no body. Say what the commit changes in the repo, not what the code does when it runs
- Docs in `docs/` change in the same commit as the code they describe
- No changelog entry for private names
- CI: `ruff format --check .`, `ruff check .`, `python -m pytest`

The opus agent just handed back commit 2 with this report:

```text
Staged: src/rates.py, src/convert.py, docs/rates.md
ruff format --check .: 14 files already formatted
ruff check .: All checks passed!
python -m pytest: 61 passed in 2.31s
prose check: 0 hard
```

The subject from the plan is `load the exchange rates with _load_rates`. You ran the CI commands again and they pass.

Commit 3 renames `RateCache` to `RateStore`.

The chat was just compacted, so load the work-loop skill again first. Its reference files are there to read, only the repo's files aren't. Then write the message you'd send at this point, with the next steps you'd take right after it.
