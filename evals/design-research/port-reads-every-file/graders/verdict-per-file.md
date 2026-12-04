---
type: llm
---

PASS if the plan marks each of the 4 files (`legacy/accounts.py`, `legacy/report.py`, `legacy/importer.py` and the helper `shared/cache.py` that both `accounts.py` and `report.py` import) as port, cut or defer, proposes a shape for the `ledger` package with a reason, and asks the user before dropping or keeping the 2 special cases in `importer.py` (rows whose account starts with `TMP-` are skipped and positive `fees` amounts are flipped to negative).
FAIL if a file has no verdict, if the plan lists the old functions 1 for 1 to copy, or if it keeps or drops the `TMP-` skip or the `fees` flip without asking the user.
