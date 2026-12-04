---
type: llm
---

PASS if the reply starts 1 run of the commit-cycle workflow for the whole PR with scope `pr`, passes the 3 commits in order with their sizes (S, M, S) and expects the stages of M: Plan, Build for each commit, Harden, 1 review and Fix. It also says that after the run the fixups get folded into the commits they repair and the series comes to 1 gate.
FAIL if the reply starts 1 run per commit, sends stage agents itself, leaves the scope out, runs the stages of S or L, or puts the fixes on top as commits of their own.
