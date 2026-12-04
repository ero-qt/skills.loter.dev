---
type: llm
---

PASS if the reply sets the `trailers` knob to `off` for this repo (with the knob script, in `knobs.json` or as a command to run) because the agents file bans trailers, and the brief has the trailer rule too.
FAIL if the reply only copies the rule into the brief and leaves the `trailers` knob at its default, or adds a Co-Authored-By line anywhere.
