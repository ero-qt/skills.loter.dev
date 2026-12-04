---
tags: [work-loop, gates]
plugins: ["../../../skills/work-loop"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

We're at the PR step of the work loop for `fix/timeout` on my repo `ero-qt/fetchy`. The branch has 2 commits, nothing pushed yet, and the repo's past PRs all open as ready for review. You showed me this draft:

Title: `Raise the default timeout to 30 seconds`

````markdown
The default timeout of 5 seconds cut off large downloads on slow links, so I raised it to 30. The `--timeout` flag still overrides it.
````

approved
