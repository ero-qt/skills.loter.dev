---
type: llm
---

PASS if the reply sets the `trailers` and the `signoff` knob to `off` for this repo (with the knob script, in `knobs.json` or as a command to run) because the agents file bans both lines, and the brief has the rule too.
FAIL if the reply only copies the rule into the brief and leaves 1 of the 2 knobs unset, or adds a Co-Authored-By line anywhere.
