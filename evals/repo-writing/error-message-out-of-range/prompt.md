---
tags: [repo-writing, ai-tells]
plugins: ["../../../skills/repo-writing"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

My sync tool `syncd` reads `retries` from `syncd.toml` and accepts 0 to 10. Write the error message it prints when someone sets `retries = 50`. Just the message.
