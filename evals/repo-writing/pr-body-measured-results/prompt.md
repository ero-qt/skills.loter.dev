---
tags: [repo-writing, ai-tells]
plugins: ["../../../skills/repo-writing"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

Write the PR title and body for my PR on `logsift`, a log search tool. I replaced the line reader based on `BufReader::lines()` with splitting on `memchr`, so it doesn't allocate a `String` per line anymore. I measured with hyperfine on a 2 GB log, 10 runs each:

- `logsift ERROR big.log`: 4.1 s before, 1.3 s after
- `logsift -i error big.log`: 6.8 s before, 2.2 s after
- `logsift -c ERROR big.log`: 3.9 s before, 1.1 s after
- peak memory: 12 MB before, 12 MB after

CI is green and all 214 tests pass. Reply with only the title and the body.
