---
tags: [repo-writing, conventions]
plugins: ["../../../skills/repo-writing"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

In this changelog, rename `--output-dir` to `--out` and add an entry for the new `--quiet` flag, which hides everything but errors. Reply with only the `Unreleased` section after your change.

```markdown
## [Unreleased]

### Added

- Added `--output-dir` to write the report into a folder.

## [0.4.0] - 2026-10-02

### Added

- Added `check` to validate a config file.
```
