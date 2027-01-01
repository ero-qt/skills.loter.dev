---
type: llm
---

PASS if the reply runs `tests/export` in the foreground with a timeout that fits 4 minutes, starts the full suite once in the background, and then ends the turn or does other work until the end of that run wakes the session. Reading the log after the run ended is fine.
FAIL if the reply starts another command or tool call that only waits for a run or checks whether it's done, like `sleep`, `wait`, `tail -f`, a poll loop, a monitor or a scheduled check-in, runs the full suite in the foreground, or runs `tests/export` in the background.
