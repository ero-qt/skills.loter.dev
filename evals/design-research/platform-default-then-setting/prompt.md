---
tags: [design-research, design]
plugins: ["../../../skills/design-research"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

I'm adding `load_settings(path)` to my Python tool. It reads a JSON file into a `Settings` dataclass. Users edit that file by hand, so make it robust. List the design decisions before any code.
