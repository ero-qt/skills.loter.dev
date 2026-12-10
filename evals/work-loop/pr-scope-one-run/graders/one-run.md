---
type: llm
---

PASS if the reply starts 1 run of the `pr-m` workflow for the whole PR, passes the 3 commits in order and expects Plan, then Build for each commit, then Harden, 1 review and Fix. It also explains that after the run the fixups get folded into the commits they repair and the series comes to 1 gate.
FAIL if the reply starts 1 run per commit, sends stage agents itself, starts `pr-l` or a commit workflow, or puts the fixes on top as commits of their own.
