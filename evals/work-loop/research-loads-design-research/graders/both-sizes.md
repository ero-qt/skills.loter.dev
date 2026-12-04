---
type: llm
---

PASS if the plan names a maintained Go TOML package and compares roughly how much code it takes with the package against parsing TOML by hand, before the commits are listed.
FAIL if the plan picks a package or a hand-written parser without comparing the size of the 2 ways.
