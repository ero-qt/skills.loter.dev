---
tags: [design-research, reuse]
plugins: ["../../../skills/design-research"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
---

I'm adding `packets/writer.py` with a `write_packet(stream, kind, payload)` function. It writes packets that `read_packet` in `packets/reader.py` can read back, with the flags always 0 for now. List the design decisions before any code.
