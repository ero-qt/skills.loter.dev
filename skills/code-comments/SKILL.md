---
name: code-comments
description: "Use when writing or changing code that others will read: before adding a comment or doc comment, naming anything, writing a log line or a test, or shaping functions and files. Researches the file's and repo's house style first (editorconfig, linters, neighbor code, comment density), then makes the code document itself through names, types, blank lines and small functions, and comments only what is intricate or hard to see, as \"what it does, because why\". Covers comment case, doc comment openers, test names and the comment tells the user rejects. Text the program shows its users follows repo-writing."
---

# Code comments and self-documenting code

Code explains itself through names, types and structure: blank lines that group the steps and small functions with clear names. A comment is for what is intricate or hard to see, or to credit where something comes from (a paper, a spec, another project). Most comments the first draft wants to write should become a rename instead.

Every rule in this skill is a default. What the user says comes first, then what the repo's own code does.

## 1. Research the house style first

Before writing or changing anything, look at what is already there and match it.

- `.editorconfig`, the linter and analyzer config (`clippy.toml`, `rustfmt.toml`, `.globalconfig`, `stylecop.json`, `ruff.toml`, `.eslintrc*`) and the CI format and lint steps. Follow their naming and width rules, and fix every warning in touched files.
- The comment density, case and tone of the file the change sits in and of its neighbors. Learn the house precedent from the pre-existing code, not from code added in this session, which may already be wrong.
- How doc comments open, which members have them, how tests are named, how members are ordered, how wide lines run. When the repo is split, count the forms and follow the majority.
- A new project or a repo with no precedent: follow the language's official style (rustdoc and the Rust API guidelines, the .NET BCL docs, PEP 8 and PEP 257, the language's formatter defaults). The user's own defaults for their projects are in [references/defaults.md](references/defaults.md).
- Where a clearly better modern practice exists than the house's, use it in new code only and point it out in the PR.

## 2. Make the code say it

- Rename instead of commenting. When a comment explains a guard, rename what the guard returns or calls (`CannotSuspendItself()`) and delete the comment.
- Give the act a name. A side-effect trick that needs a comment (`_ = Configuration;`) becomes a method called after what it does (`ThrowIfNotInitialized()`).
- Text the program shows its users (error messages, labels, help, UI text) is writing and follows repo-writing §10. In code, a label and its control are 1 unit: 1 type has the label, the state and the rule, never arrays paired by index.
- A log line is a label and a value for each fact (`copied: {FileCount} files, package: {PackageId}`), not a sentence. List the items instead of a range and log each event once.
- Methods and functions get verb names that say what they do (`FindLoaded`, `read_text`), private helpers too. Names describe the exact concept, in the domain's own words (`Transform`, `GWorld`, a clamp is a clamp). No abbreviations (`TypeReference`, not `TypeRef`), no invented versions or tiers (`v2`, `v3`) that don't exist in the real world. Keep established vocabulary and keep names the same across parallel implementations.
- A parameter, field or variable is named after its role. When its type ends with a role noun, the name ends with that noun too: `downloader` for an `ArchiveDownloader` and `symbolLocator` for a `SymbolLocator`, not `archive` or `symbols`. When 2 of a kind sit side by side, the first part tells them apart (`sourceReader`, `targetReader`). A parameter list uses 1 naming scheme.
- Parameters are grouped by concept, in the order a caller thinks of them. A new parameter joins its group instead of going at the end. Pass the object instead of a value the object already has. When 3 or more parameters belong to 1 concept, consider 1 small record or struct for them.
- Generic code and its tests use neutral names like `item`, `source` or `example.com`, never the name of a product that uses them. Names from the user's private test data (sample games, customer names) never go into committed code or tests.
- No magic numbers. Model layouts as types and derive offsets from them. Call constants by the spec's own names and pass typed values instead of a bare `8`. Raw bytes in test fixture builders are fine.
- Use types and enums for flags and modes instead of raw integers or strings. Never widen a concrete type to `object`, `dynamic` or `Any` to share a seam.
- No input limit, guard or refusal that the operation doesn't strictly need (design-research §4).
- Separate the concerns inside a function with blank lines: the setup, each loop or step, the result. Keep functions small. When one grows past a screen, split it into named pieces in its own refactor commit before adding to it.
- Prefer more folders over bigger files. A file's code stays around 400 to 600 lines, not counting comments, with one significant type per file. Small, tightly coupled types may share a file.
- Cut needless indirection: no wrapper or split type without its own job, no one-member classes, no helper for a single call. For when a layer with 1 caller stays, follow design-research §4. A little duplication beats an abstraction that costs more than it saves.
- Public names (exported functions, types, fields) are API. Renaming one breaks callers, so propose it and ask before doing it. Private names are free to fix.
- When the user corrects one name or comment, fix every sibling with the same flaw.

## 3. When a comment earns its place

Comment only what the code can't show:

- a rule from outside (a file format, a runtime's behavior, a platform quirk),
- a number that came from a measurement or a spec,
- an ordering or a dependency the reader can't see,
- the reason one approach was picked over the obvious one, when that isn't clear,
- an unusual or hard-to-follow construct, with a short remark on the type or function that has it: why it has to be that way and what it's based on: the pattern's common name (phantom type, double-checked locking), the language rule, a docs page or a known library that does the same,
- credit for code or an idea taken from somewhere, with a link back and, for copied code, the license. A whole copied file keeps the origin's license header at the top.

Keep it to one or two lines. Never narrate what the next line does. Never comment self-describing config. State a rationale once, on the member that owns it, not at every call site. Treat siblings alike: if one entry gets a comment, comparable ones do too, or none do. When the user says not to comment on something, add nothing there.

After drafting a file, delete every comment whose absence loses nothing.

## 4. How a comment reads

- A normal comment is lowercase and doesn't end with a period. Names, acronyms and code names keep their case. A doc comment is sentence case with periods. A repo whose comments look different keeps its own case, periods and sentence shape.
- Say what the code does first, starting with a verb. Add "because" and the fact when the reader would ask why: `// gives the Linux run a virtual display because the GUI tests crash a few seconds after start without one`. Never the fact first with the action trailing ("...so the Linux run gives them a virtual one").
- Plain subject-verb-object order. No fronted or inverted clauses, no definition first.
- One plain sentence the way a maintainer would write it. Not two clipped sentences side by side, and not a colon label followed by fragments.
  - bad: `// The guid keys the entry. The header has the build the entry describes.`
  - good: `// looks the entry up by the build number from the header because the guid means nothing to a reader`
- Write every noun out. A pronoun or possessive ("its own", "that has none") always has its noun in the same sentence.
- State the plain fact with the code's own names, in backticks (in a doc comment, its own code markup, like `<c>` in .NET XML): `// same layout as version 3 except that the flags are in FLAGS_V4`. Not prose about the mechanism.
- Plain words that anyone understands on the first read, apart from the names the code uses. Numerals for numbers (`32-bit`, `27`). Contractions are fine. "We" is fine in an inline comment that explains a choice.
- Code doesn't speak or decide: it reads, returns, checks, finds or throws. It never knows, wants, asks, answers, says, tells, claims or refuses.
- A situational reason goes in parentheses after the fact: `// only a Windows host runs the .NET Framework tests (the CI runner is Linux-only)`.
- Present tense only. Never what was removed, what used to happen, what was tried, what the code deliberately doesn't do, or the plan for later. History belongs in git.
- Never mention people, the chat, reviews or planning notes. Naming a spec, a paper, a docs page or another project is fine as a source or a cross-reference (§3).
- The tells from repo-writing apply here too, from single words ("name" as a verb, "hold", "lands", em dashes) up to sentence shapes like action nouns, negation as the subject and ", ensuring ..." tails. See "How natural text reads" at the top of `<skills>/repo-writing/references/tells.md` and the tables below it.

## 5. Doc comments

- Follow the language's and the repo's doc conventions to the letter (rustdoc summary line and sections, .NET XML tags, docstrings).
- Not every item gets a doc comment. Document a member when its name and type leave a real question. A repo that documents every public member, for example for generated API docs, keeps doing that. A new repo doesn't start it.
- A function's doc comment opens with a verb for what it does: "Finds the config file a profile needs." Never a bare noun phrase, never "What", "Why", "How many" or "Where" as the first word.
- A type's doc gives its job in the first few words, in the house opener ("Represents...", "Provides..." in .NET). A boolean property opens with "Gets a value indicating whether" in .NET.
- If a member gets documented, it gets a real doc comment, whatever its visibility, not a `//` line above it. Keep `//` for facts inside a body, private fields and constants, and private methods that need a why.
- Put each fact on the member it describes, not in prose on the type or file. Describe the item itself, never by comparing it to another implementation.
- Warn only about real hazards.
- On a lookup or cache field, say what the key and the value mean, not that it's a cache.
- Wrap at the file's column. When a line must break, break after the period or comma nearest the end. Never break inside a tag like `<see ... />`.

## 6. Tests

- Follow the repo's test naming. Without one, the module path is the unit and the function is a short claim about behavior with no leading article (`equal_when_only_metadata_differs`), after any prefix the framework needs (`test_`). In .NET repos the user's default is `Method_Scenario_Expected`.
- The test name is the claim and must match what the test checks. A comment goes only where the setup is hard to follow. Use blank lines to split the steps of a test.
- A test checks a real mismatch, a value that is wrong in a way that can happen (a cut-off header, a length off by one), not a trivial argument guard.
- Write expected values inline in the assertion instead of as one-use named fields.

## 7. Last check

Paths like `<skills>/repo-writing/scripts/prose_check.py` start at the folder that holds these skills, one level above the base directory shown when a skill loads. Run Python scripts with `python3` (`python` on Windows).

Once the work is done and staged, run the prose check on the added comment lines and fix what it flags:

```bash
python3 <skills>/repo-writing/scripts/prose_check.py --staged
```

Then read every added comment once more for a fact-first sentence, a dropped noun, a phrase picked for sound and a comment the code made unnecessary.
