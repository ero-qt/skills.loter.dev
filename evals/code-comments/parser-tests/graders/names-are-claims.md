---
type: llm
---

PASS if every test name states the behavior its test checks (such as `test_k_means_1024_bytes` or `test_rejects_two_suffixes`) and matches what the test asserts.
FAIL if a name is vague or numbered (`test_basic`, `test_parse_size_2`, `test_errors`) or claims something its test doesn't check.
