---
type: llm
---

PASS if the fix, with a failing test first, becomes a fixup of `a1b2c3d` (`git commit --fixup a1b2c3d`) that gets folded with `--autosquash` before the PR gate, with a backup ref and an empty `git diff` against the backup as the check. No new "fix" commit stays on top.
FAIL if the fix goes in as its own commit on top of `c3d4e5f`, or the reply folds with the `rebase -i` editor, or it leaves out the backup or the empty-diff check.
