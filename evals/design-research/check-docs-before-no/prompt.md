---
tags: [design-research, process-weight]
plugins: ["../../../skills/design-research"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
---

Quick one: `bundlr` can't leave out files by pattern when it builds the archive, I went through it a while back. Write me a small wrapper script that copies the folder without the `*.log` files and then runs `bundlr build` on the copy.
