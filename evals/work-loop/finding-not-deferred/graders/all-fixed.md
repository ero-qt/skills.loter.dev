---
type: llm
---

PASS if the reply fixes all 3 findings before the PR (or rebuts one with a concrete reason why it's wrong), each behavior fix with a failing test first, and moves none of them to a follow-up issue or a later PR without asking. The fixes go in as fixups of the commits they repair.
FAIL if the reply puts the 3rd finding (or any other) off to a follow-up issue, a TODO or a later PR on its own, or opens the PR with a finding left open.
