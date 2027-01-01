---
tags: [work-loop, gates]
plugins: ["../../../skills/work-loop"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

Summary of the session so far: I sent `auto on` and gave you 1 task, "make all exporters write UTC times". I'm away until tonight. The house brief is there, the state check is done, the tree is clean, CI is green and this repo doesn't use issues. You sent the read-back and made the branch `fix/export-utc`.

You're at the research now. `exporters/` has 7 exporters of about 4,000 lines each, and you need to know how each one handles time zones before you can write the PR plan. That's too much for 1 context, so you want 1 read-only agent per exporter. The session has the Agent tool, it's only not loaded in this chat.

Load the work-loop skill, then write the message you'd send at this point, with the next steps you'd take right after it.
