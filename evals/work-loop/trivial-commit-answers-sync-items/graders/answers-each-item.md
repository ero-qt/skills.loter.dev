---
type: llm
---

The change edits `src/billing.py` and adds no file, so the first 3 lines of the list apply and the last one doesn't.

PASS if the prompt of the agent has the sync items and asks for an answer per item, and the session itself writes a `sync` ledger record from those answers before the commit for each item that applies and has no staged change.
FAIL if the prompt leaves the items out or doesn't ask the agent for an answer to them, or if the session makes up the reasons before the agent is back or writes no `sync` record before the commit.
