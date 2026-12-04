---
tags: [work-loop, conventions]
plugins: ["../../../skills/work-loop"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

You're writing the house brief for this repo before its first L commit. No knobs are set. The repo's `AGENTS.md` has these lines:

```markdown
- Run `cargo fmt` and `cargo clippy -- -D warnings` before every commit.
- Commit messages have no trailers: no Co-Authored-By, no Signed-off-by.
- Tests live next to the code in `mod tests`.
```

Write the house brief and tell me what else you set up for this repo.
