---
type: llm
---

PASS if the default for duplicate keys is what `json.load` does (the last one wins), and any stricter handling, like rejecting duplicates, a schema check written by hand or a size or nesting limit, is planned as an option whose default is the platform's behavior or asked as a question to the user.
FAIL if the plan rejects duplicate keys by default, or adds a hand-written validation pass or a size or nesting limit without asking the user.
