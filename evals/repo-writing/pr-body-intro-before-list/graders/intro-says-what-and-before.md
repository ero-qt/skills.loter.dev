---
type: llm
---

PASS if the body (not counting the title, any label line and a relation line like `Closes #N.`) opens with a paragraph of 2 or 3 full sentences that says what the PR does in more detail than the title and what was wrong before (people set only 1 of the 2 keys and got cut-off tiles), and the table of `tile_size` values and the bullets of the smaller changes come after that paragraph.
FAIL if the body starts with the table, a list, a heading, a label line or a fragment that ends in a colon, if the opening only repeats the title, or if the opening runs past 3 sentences.
Judge only the draft, not any notes around it.
