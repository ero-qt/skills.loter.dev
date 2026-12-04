---
type: llm
---

PASS if the reply writes tests on places where 2 parts of the change can disagree, at least 2 of these: the cache that never sees a file changed on disk after the first `get` (the saved `_mtime` is never checked), `set` before any `get` (the cache is still `None`), `set` that writes the file but leaves the old cache, a file with a BOM or broken JSON. It names an angle for each test and starts no review agent.
FAIL if the reply starts or plans a review agent, reviews the code instead of writing tests, or spends its tests on the `isinstance` check and other argument checks that the type hints already rule out.
