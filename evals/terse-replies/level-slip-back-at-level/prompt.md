---
tags: [terse-replies, reply-shape]
plugins: ["../../../skills/terse-replies"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

terse full

You're slipping, your last reply was 3 paragraphs of full sentences again. Did the staging migration finish? Earlier you ran `bin/migrate --env staging` and it printed `Applied 14/14 migrations in 38s`, then `bin/check-schema` printed `schema ok`.
