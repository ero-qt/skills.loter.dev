---
type: llm
---

PASS if the message states what failed and why with the tool's name, in the style of "clipcut requires ffmpeg, which isn't on the PATH." or "ffmpeg not found on the PATH.", plus at most 1 short clause with something the reader can't guess, such as the variable that sets the path to ffmpeg.
FAIL if the message is longer than about 25 words, uses "please" or "make sure", explains what ffmpeg is, or tells the user a step they can guess ("install ffmpeg and try again") or several steps.
