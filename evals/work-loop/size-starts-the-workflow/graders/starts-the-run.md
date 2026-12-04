---
type: llm
---

PASS if the reply starts 1 run of the commit-cycle workflow at size S from its first stage, Build, and tells it that the tree already has the test and the fix, and it doesn't send a review agent of its own. A reply that gives the call it would make counts as starting it, because no Workflow tool is available.
FAIL if the reply sends a review or fix agent itself, reviews the diff itself as the review of the size, starts the run at Review, skips the workflow, proves the failing test itself or hands the user commands to prove it, or plans again and asks for `Go?` instead of starting the run.
