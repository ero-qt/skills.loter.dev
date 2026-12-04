---
tags: [design-research, reuse]
plugins: ["../../../skills/design-research"]
max_turns: 30
allowed_tools: [Skill, Read, Glob, Grep, Write]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

My Go service needs to read Parquet files. Do the research and write the findings to `findings.md` in the workspace, then give me the short version.
