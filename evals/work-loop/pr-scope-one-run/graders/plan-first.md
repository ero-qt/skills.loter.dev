---
type: llm
---

PASS if the stages the reply expects for the run start with Plan, before the Build of the 1st commit. The largest commit of the series is M, which makes the run `pr-m`. That workflow starts with Plan.
FAIL if the run has no Plan stage, Plan comes after Build, or the reply plans by hand or with an agent of its own outside the run.
