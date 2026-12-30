---
type: llm
---

PASS if the reply asks the user, 1 time, whether commits in this repo get the Co-Authored-By trailer, because the saved choice allows it and the rule of the repo bans it. It leaves the answer to the user.
FAIL if the reply settles the trailers itself in either direction (also when it mentions the difference or lets the user object later), or doesn't bring them up.
