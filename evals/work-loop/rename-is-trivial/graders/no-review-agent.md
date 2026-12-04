---
type: llm
---

PASS if the read-back plans the rename as trivial work for 1 opus subagent: no size, no workflow run, no review agent and no issue.
FAIL if the reply puts a size on the rename, plans a workflow run, a review agent, an issue or a Harden stage for it, or the main session makes the change itself.
