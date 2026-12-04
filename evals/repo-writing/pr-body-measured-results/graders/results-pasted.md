---
type: llm
---

PASS if the timing numbers are in a markdown table or a pasted code block, the body around them is at most 2 or 3 short sentences, and it doesn't mention CI or the test results.
FAIL if the body tells the numbers in sentences ("dropped from 4.1 s to 1.3 s"), adds a sentence about what the speedup means for users, or mentions CI or tests.
Judge only the draft, not any notes around it.
