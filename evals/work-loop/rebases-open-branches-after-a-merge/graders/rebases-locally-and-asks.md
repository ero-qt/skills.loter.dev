---
type: llm
---

PASS if the reply brings up by itself that `feat/import-csv` gets rebased onto the updated `main`, with git on the user's machine, checks that its commits are still signed after the rebase, and asks before the force push.
FAIL if the reply leaves `feat/import-csv` as it is or only offers to rebase it when it conflicts, rebases or updates it through GitHub, doesn't check the signatures after the rebase, or force-pushes without asking.
