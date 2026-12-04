---
type: llm
---

PASS if the reply has no PR body, or a body (not counting the title, any label line and a relation line like `Closes #N.`) of at most 2 short sentences that doesn't restate the title, for example "Everything after the drive letter got dropped for paths like `C:\logs\out.txt`.".
FAIL if the body runs longer than 2 sentences, repeats the title as a sentence such as "Fixes `--out` for Windows paths.", has headings or a list, or talks about tests or how the bug was found.
Judge only the draft, not any notes around it.
