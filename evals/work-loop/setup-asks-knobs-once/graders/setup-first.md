---
type: llm
---

PASS if the reply starts with the setup for this repo: it reads the house style (`AGENTS.md`, CI, the changelog), plans the house brief, and asks once for the knobs that were never set (like docs, issues, trailers), with a default for each knob that has one, in or with the read-back of the task. It does not ask about auto mode.
FAIL if the reply goes straight to the task with no setup, or asks about each knob in a separate turn, or sets the knobs without asking.
