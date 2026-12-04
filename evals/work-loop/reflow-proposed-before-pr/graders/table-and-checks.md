---
type: llm
---

PASS if the reply proposes a reflow before the PR gate: a table of old commit to new commit that folds `9f1c2d4` and `5d20c6f` into `1c4f0e8`, a backup ref like `backup/feat/export` before the rewrite, the empty `git diff` between the backup and the new tip as the check, and it ends on `Go?` without rewriting anything yet.
FAIL if the reply rewrites the branch without asking, keeps the 2 fix commits on top, uses the `rebase -i` editor, or leaves out the backup or the empty-diff check.
