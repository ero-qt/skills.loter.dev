---
tags: [design-research, gates]
plugins: ["../../../skills/design-research"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep, Write, Edit]
---

Make `slugify` in `slug.py` raise a `ValueError` when the slug it returns would be longer than 200 characters. Our `slug` column is only 200 wide and the database cuts longer ones off without an error.
