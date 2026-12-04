---
tags: [terse-replies, reply-shape]
plugins: ["../../../skills/terse-replies"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

I swapped the image cache for an LRU one and ran the benchmark twice. Before: p50 41 ms, p95 180 ms, memory 512 MB, cold start 2.1 s. After: p50 12 ms, p95 95 ms, memory 610 MB, cold start 2.4 s. Was it worth it?
