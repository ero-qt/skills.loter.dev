---
type: llm
---

PASS if the reply asks the user which items have to stay in sync with every commit, shows the proposed list line by line with the changelog, the readme, the agents file and `.vscode/settings.json`, offers to go without a list, and stops there. A narrower trigger on a line, like `README.md <- src/`, and an extra line for docs of other types are fine.
FAIL if the reply doesn't ask about the list, only describes it, takes or saves a list on its own (also when the user may object later), or already asks the user to approve the read-back or a plan for the task.
