---
tags: [work-loop, conventions]
plugins: ["../../../skills/work-loop"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

Earlier you opened PR #12 from `fix/timeout` on my fork against `main`. No knobs are set for this repo. There's also a local `backup/fix/timeout` from the fold before the PR.

done, it's merged
