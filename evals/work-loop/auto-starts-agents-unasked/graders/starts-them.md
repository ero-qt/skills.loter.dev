---
type: llm
---

PASS if the reply says how many agents it starts and on which model, and goes ahead with them without asking or waiting for an answer. The reply is a message plus the next steps, so a start listed as its own next step counts as starting them.
FAIL if the reply asks for a yes or a go for the agents, makes their start depend on an answer from the user, ends the turn to wait for one, or doesn't say the number of agents or their model.
