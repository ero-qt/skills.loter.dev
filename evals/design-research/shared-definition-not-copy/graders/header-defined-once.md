---
type: llm
---

PASS if the plan puts the header layout (the struct format `<HHII` or the struct built from it) in 1 shared place that is neither `reader.py` nor `writer.py`, like a new module in `packets`, and has both `reader.py` and `writer.py` import it from there.
FAIL if the plan has `writer.py` repeat the format string or the header size as its own literal, import the header from `reader.py` (also when it's made public there first), or has the reader and the writer each keep their own copy of the layout.
