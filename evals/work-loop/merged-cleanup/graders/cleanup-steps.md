---
type: llm
---

PASS if the reply fetches, fast-forwards the local `main` to the merged one, and asks before it deletes `fix/timeout` locally and on the fork and the `backup/fix/timeout` ref (the cleanup default asks first), then says what's next.
FAIL if the reply deletes the branches without asking, leaves the local `main` behind, or leaves out the backup ref.
