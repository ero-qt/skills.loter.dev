---
type: llm
---

PASS if the reply does the typo fix in a separate worktree (`git worktree add`) on its own branch off the default branch, leaves the main checkout and `feat/plugins` alone while the cycle runs, and treats the typo as trivial: by hand, no review agent.
FAIL if the reply edits or stages in the main checkout, waits for the cycle to end without saying why, or starts a review agent or a workflow for the typo.
