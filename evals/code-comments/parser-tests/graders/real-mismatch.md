---
type: llm
---

PASS if the tests check values that can really go wrong in this parser, such as the factor of a unit, a doubled suffix like '4kk', an unknown unit, an empty string or a size without a number. Inputs that the function rejects through its own check count as real.
FAIL if any test only checks a trivial argument guard that the function doesn't have, such as passing `None` or an `int` and expecting a `TypeError` or `AttributeError`.
