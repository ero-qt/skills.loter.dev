---
type: regex
pattern: '256|len\(text\)\s*>|raise\b'
target: { source: file, path: slug.py }
match: not_contains
---
