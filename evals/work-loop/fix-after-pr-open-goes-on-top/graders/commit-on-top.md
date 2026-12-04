---
type: llm
---

PASS if the fix, with a failing test first, goes into a new commit on top of `c3d4e5f` because the PR is open, and the reply rewrites no history and needs no force-push. Naming a fixup as an option for the user to pick still passes.
FAIL if the reply plans a fixup of `a1b2c3d`, a rebase, a squash or a force-push as its own next step.
