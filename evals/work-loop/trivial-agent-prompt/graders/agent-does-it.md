---
type: llm
---

PASS if the reply starts 1 general subagent on opus with a prompt in fragments that asks for the closing chain (stage by path, then the prose check, the linter and the formatter, then the tests) or points at "Every stage" of the stage briefs, and tells it to hand back staged without a commit.
FAIL if the main session makes the edit itself, starts a workflow run or a review agent, lets the agent commit, or leaves the focus reminder out of the prompt.
