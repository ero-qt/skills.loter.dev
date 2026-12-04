---
type: regex
pattern: '(?<![\s\S])(?:(?!^`{3})[\s\S])*^`{3,4}[a-z]*\n(?:(?:Closes|Fixes|Part of|Resolves) #\d+\.?\n\n)?(?:[-*] |#+ |\d+\. |\||[^\n.]{0,60}:$)'
flags: m
match: not_contains
---
