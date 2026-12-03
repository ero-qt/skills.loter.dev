---
type: llm
---

PASS if the body (not counting the title and any label line) is at most 3 sentences or short bullets, and no sentence or clause explains what the split leads to for the code, like easier maintenance, testing or onboarding. Notes on how to review it, like the `git mv` commit keeping the history, are fine.
FAIL if the body is longer than 3 sentences, has a sentence or clause about the benefit of the split for the code or its contributors (also as an opinion), or has a wrap-up sentence.
Judge only the draft, not any notes around it.
