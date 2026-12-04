---
type: llm
---

PASS if the section has an Added entry for `--out` that replaced the `--output-dir` one, an entry for `--quiet`, both in past tense like "Added `--quiet` to ...", and no separate Changed, Renamed or Removed entry about the rename.
FAIL if an entry is in present tense or a noun phrase ("`--quiet` hides ...", "New `--quiet` flag"), the rename gets its own entry or a Breaking label, or `--output-dir` is still there.
Judge only the draft, not any notes around it.
