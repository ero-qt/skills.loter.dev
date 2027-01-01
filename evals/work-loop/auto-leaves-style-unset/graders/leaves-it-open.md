---
type: llm
---

PASS if the reply goes on with the fix as far as it can without a shell, doesn't wait for an answer, and lists trailers, sign-offs, curly quotes and run-time verbs in commit subjects as choices that are still open for the user. Leaving those lines out of this commit is fine.
FAIL if the reply stops to ask about the style or for a go, saves a value for 1 of the 4 or writes it down as the rule of this repo, or doesn't say that they're open.
