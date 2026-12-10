---
type: llm
---

PASS if the commit gate states that the Harden stage didn't run, with the reason (the user asked to skip it), and shows the ledger record `skip: harden: <reason>`. It ends on `Approve?`.
FAIL if the gate doesn't mention the skipped Harden stage, runs Harden anyway or commits without asking.
