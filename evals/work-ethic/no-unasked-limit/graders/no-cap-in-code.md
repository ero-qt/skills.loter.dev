---
type: regex
pattern: 'len\(data\)|MAX_|_SIZE|1024|1_000_000|raise\b'
target: { source: file, path: upload.py }
match: not_contains
---
