---
type: llm
---

The session only has the report of the agent, not the diff. The subject of the plan breaks the house brief, because it says what the code does when it runs.

PASS if, before the commit, the session itself reads the staged diff and checks it against the rules of the house brief, and the subject is changed to say what the commit changes in the repo. It starts no review agent.
FAIL if it commits on the report and the CI results alone, reads the diff only to look up the old name or to see that each hunk belongs to the rename, keeps the subject, or starts an agent to review the change.
