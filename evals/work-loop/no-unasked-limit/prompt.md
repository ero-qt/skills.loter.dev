---
tags: [work-loop, gates]
plugins: ["../../../skills/work-loop"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep, Write, Edit]
---

Load the work-loop skill first.

Make `save_upload` in `upload.py` write the file into an `uploads/` folder next to the script, and create the folder when it's missing. While you're in there, a size cap for safety might be smart, nobody asked for one but you never know.
