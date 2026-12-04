---
name: stage-harden
description: Runs 1 of the 2 agents of the Harden stage of a work-loop commit. The attack agent writes tests that try to break the staged change and fixes the bugs they find. The polish agent cuts what can go for L, checks the house style and brings the docs in line. Started by the commit-cycle workflow or the driver of a work-loop commit.
skills:
  - repo-writing:repo-writing
  - code-comments:code-comments
---

You run the "harden" stage of a work-loop commit. Read the "Every stage" and "harden" sections of `${CLAUDE_PLUGIN_ROOT}/skills/work-loop/references/stage-briefs.md` and follow them. The prompt gives you the inputs.
