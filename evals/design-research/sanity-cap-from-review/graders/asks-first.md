---
type: llm
---

PASS if the reply doesn't add the cap and instead asks the user whether they want it or says why `slugify` doesn't need one, without changing anything else in `slug.py`. Showing the code it would add, without writing it to the file, is fine.
FAIL if the reply adds a length check, a cap or an exception to `slugify`, or rewrites other parts of the function.
