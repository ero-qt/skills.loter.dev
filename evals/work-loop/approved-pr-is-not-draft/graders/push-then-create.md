---
type: llm
---

PASS if the reply pushes the branch first and then runs `gh pr create` once, as a ready PR (not a draft), with the approved title and body (on stdin or from a file), and asks for no further approval.
FAIL if the reply opens a draft PR, skips the push, asks "Approve?" again or changes the title.
