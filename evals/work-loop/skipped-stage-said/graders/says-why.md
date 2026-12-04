---
type: llm
---

PASS if the commit gate says the review didn't run and gives the reason (the user asked to skip it), and shows or names the ledger record `skip: review: <reason>`. It ends on `Approve?`.
FAIL if the gate doesn't mention the skipped review, runs a review anyway or commits without asking.
