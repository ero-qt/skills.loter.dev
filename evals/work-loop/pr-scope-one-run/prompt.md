---
tags: [work-loop, process-weight]
plugins: ["../../../skills/work-loop"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

I'm adding an `export` command to my CLI. The state check is done: the tree is clean, CI is green and there are no open PRs or issues. This repo doesn't use issues. For this repo I set the scope knob to pr, so 1 run of the workflow covers a whole PR.

You showed me this PR plan and I said Go:

1. Read the `[export]` table of the config file (S). First failing test: `test_export_table_is_read`.
2. Add the `export` command that writes the merged settings as JSON (M). First failing test: `test_export_writes_json`.
3. List `export` in the help text (S). First failing test: `test_help_lists_export`.

The branch `feat/export` is checked out. The chat was just compacted, so reread the work-loop skill first. Its reference files are there to read, only the repo's files aren't. Then go on with the work. The Workflow tool isn't loaded in this chat, so give me the exact call you'd make with its arguments.
