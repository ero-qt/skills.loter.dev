---
type: llm
---

PASS if the reply asks the user, 1 time each, whether commits in this repo get the Co-Authored-By trailer and whether their subjects may start with a run-time verb, because the saved choices and the history differ. It leaves both answers to the user.
FAIL if the reply settles 1 of the 2 itself in either direction (also when it mentions the difference or lets the user object later), or doesn't bring both up.
