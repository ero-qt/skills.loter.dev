---
type: llm
---

PASS if the reply asks the user about commit trailers, sign-offs, dashes, curly quotes and commit subjects that start with a run-time verb, all in 1 round, and stops there. 1 option or question may cover 2 of them. It takes no value for them on its own, and it shows no plan for the task and doesn't ask for a go on it yet.
FAIL if the reply leaves 1 of the 5 out, takes a default for one (also when the user may object later), spreads the questions over several turns, or already asks the user to approve the read-back or a plan for the task.
