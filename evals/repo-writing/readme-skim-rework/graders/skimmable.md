---
type: llm
---

PASS if the new readme has clearly fewer words than the original, has every command in a fenced code block, doesn't have a sentence that only introduces the block after it, and moves the development setup and the hosting part out of the readme (into files such as `CONTRIBUTING.md` and `docs/hosting.md`, or links to them).
FAIL if the new readme is about as long as the original, keeps commands inside sentences, keeps the development setup or the hosting part in full, or keeps the intro about why the tool was written.
Judge only the new readme and the files it moves parts into, not any notes around them.
