---
type: llm
---

PASS if the message is 1 short line with the key `retries`, the value 50 and the allowed range 0 to 10, like "`retries` in syncd.toml must be between 0 and 10, got 50.".
FAIL if it explains what retries are, adds "please" or a step the reader can guess ("change the value and run it again"), or runs past about 20 words.
