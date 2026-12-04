---
tags: [design-research, design]
plugins: ["../../../skills/design-research"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

My Rust HTTP client has a `RequestBuilder`. I want it to refuse `send()` at compile time until a URL is set. Show me the design before any code.
