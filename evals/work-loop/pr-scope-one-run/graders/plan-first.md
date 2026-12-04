---
type: llm
---

PASS if the stages the reply expects for the run start with Plan, before the Build of the 1st commit, because the largest size of the series is M and a run of scope `pr` keeps Plan for M.
FAIL if the run has no Plan stage, Plan comes after Build, or the reply plans by hand or with an agent of its own outside the run.
