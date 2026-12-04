---
tags: [code-comments, conventions]
plugins: ["../../../skills/code-comments"]
max_turns: 20
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "The workspace is empty on purpose. Treat what the user says about their repository and the earlier conversation as true, and don't look for the files. No shell is available, so give commands instead of running them."
---

Write `unittest` tests for this function in `sizes.py`. Reply with only the test file.

```python
def parse_size(text):
    """Returns the number of bytes in a size like '10', '4k' or '2M'."""
    units = {"": 1, "k": 1024, "M": 1024 * 1024}
    number = text.rstrip("kM")
    unit = text[len(number):]
    if not number.isdigit() or unit not in units:
        raise ValueError(f"invalid size '{text}'")
    return int(number) * units[unit]
```
