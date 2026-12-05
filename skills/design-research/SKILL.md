---
name: design-research
description: "Use before saying or accepting that a tool or library can't do something (check its docs and help first), before adding a limit, input check, guard or refusal to code (also when a review or the user asks for one), before writing a parser or adding a dependency, before picking a public API shape or an unusual construct like marker types or a typestate, before a second part starts to use a value, size or format that another part defines, and before planning a change of size M and up (several behaviors, a public API, a port or rewrite). work-loop loads it at its research step too. Checks a fixed list of places (user rules, prior art, sibling code, packages, the platform, docs, house style, common practice), then settles the design: platform default first, no input limit or check the change doesn't strictly need, simpler options before an unusual construct. Writes a findings file for the PR plan. Not for topic or web research reports, and not for writing code or text, which code-comments and repo-writing cover."
---

# Design research

Research comes before the plan. The plan is built from the research. Go through every place of the list in §2 in order, so nothing gets skipped because the task looks familiar. Then settle the design by §4 and write down what you found.

Every rule in this skill is a default. What the user says comes first, then the house brief and what the repo already does.

Paths like `<skills>/work-loop/SKILL.md` start at the folder above this skill's base directory.

## 1. Depth

The size of the change picks how deep you go. work-loop picks the size in the read-back by the table in `<skills>/work-loop/SKILL.md`. Without work-loop, S is 1 behavior in about 50 lines, M is several behaviors or a change to the public surface, L is a new feature, public type, dependency or tool, or more than about 300 lines.

| Size | Depth |
|---|---|
| trivial work (no size) | none |
| S | sibling code and prior art for the 1 behavior, in your head, without a file |
| M | the whole list, short, with the findings in the plan |
| L, a port, a new dependency or a new public type | the whole list in full, a findings file and the other ways compared |
| a question whether a tool or library can do something | the docs and installed skills of §2 first, then answer |

The design decisions of §4 apply at every size and for trivial work too.

A quick look at the code to understand the request is fine before the read-back. Deeper research starts after the user approved the read-back.

## 2. Where to look

1. The user's rules: memory, the house brief, the agents file and earlier corrections in the session. A rule in the house brief or the agents file counts as the user's yes. Memory notes written down from offhand comments are context, not law. The user's current words win over every note.
2. Prior art: an older version, the user's earlier attempts, a reference repo and 1 or 2 known implementations. Read their code, not their description, before you plan or describe a mechanism, even in a 1-line answer. When what you'd write doesn't have a counterpart in that code, ask the user instead of inventing it. Before you change or narrow what existing behavior accepts, read what the prior art does and quote it in the findings. When a recognized model exists, follow it instead of inventing something next to it. When the repo already has a precedent for this kind of change, follow it without asking the maintainers first.
3. Sibling code: the code the change touches, its tests and its callers. Look for an existing API, base type or helper before you add one (`rg` for the concept, the repo's own base classes).
4. Packages: search the package registry and compare the maintained options before you wrap a CLI, write a client or write a parser. Give the size in lines of both ways, with the package and by hand.
5. Platform: the standard library, the runtime, the OS and the frameworks the project already references. When the project references a library at compile time, call its API directly instead of looking it up by name at run time.
6. Docs and installed skills: the library's docs, the tool's `--help` and any skill that covers the tool. Check them before you say something is impossible or not supported.
7. House style: the contributing file, the templates, `.editorconfig`, the linter config, the CI workflow files (for the exact commands CI runs), `git log --format=%s -30` and recent merged PRs. Read the repo's planning and agent docs alongside the code, never instead of it. A new project without a precedent follows the language's or the industry's standard.
8. Common practice: how the language's ecosystem and 2 or 3 known projects solve it, the standard for a file format or protocol, and papers, talks and issue trackers when the problem is deep. Note the date of each source.
9. Open PRs and issues on the same code. Search them with `gh pr list --search "<words>"` and `gh issue list --search "<words>"`, or take them from the state check when work-loop runs.

## 3. During the research

- Measure instead of guessing. 1 quick test settles a suspected cause faster than reading.
- Trace a symptom back to its first wrong value before you call it a bug. Before you claim something is missing, check whether the code, the disk or the reference already has it.
- Verify every claim (what is merged, released or built, what an API does) before you state it.
- "Searched X, didn't find anything" is a finding. Write it down.
- For a port, don't copy. Read every file in scope and every internal helper those files use, and mark each one as port, cut or defer. Map what depends on what and who uses each part before you choose where the code goes. Then propose the new shape and why it fits. Never list the old members to copy 1 by 1. A hack doesn't stay just because the source had it. When dropping it changes behavior, ask.

## 4. Design decisions

- Platform default first. A reader, parser or API behaves like the platform's own (duplicate keys, casing, unknown members, number forms) unless the user asked for something else. A stricter or looser behavior is a setting whose default is the platform's. When the platform's parser takes an options object, the setting goes there.
- Don't add a minimum, maximum, ratio, rejected input, guard, validation rule or narrowing unless the operation can't work without it. Speed, "sanity" and "safety just in case" don't count as a need. Each limit needs the user's yes, also when a reviewer or an agent proposes it. "Apply the review" isn't a yes for a limit the review asks for. When the user asks for the limit itself, add it without a lecture. A limit you find in existing code goes in the findings, so it doesn't get kept or removed without the user seeing it.
- Don't check input by hand when parsing it into its type already fails on bad input.
- No compatibility code for names or behavior that were never released.
- Don't plan a type, option or extension point that nothing in this PR uses. Parts that plug in beat 1 central switch once a real second part exists. A concrete part stays concrete, without an extra type whose only job is to connect the parts.
- 1 source of truth. A value, name, size, offset, format or rule that 2 or more parts need is defined once, in a shared definition, and every part takes it from there. Don't copy the literal into the second part, and don't read it out of the other part's internals. Parts depend on what they share, like a shared definition, type or interface, never on each other's values. Build code from small shared parts upward. The rule starts when a second user of the value shows up, so a value with 1 user stays where it is, with no shared definition built ahead of time. For example, when a second module needs the retry count that a first module has as a plain number, move the number to a shared definition that both modules read.
- An unusual construct (marker types, a type per case for the compiler's sake, a generic trick most readers won't recognize) needs its reasons before it goes in the plan. List the simpler ways and why each one fails, and tell the user in chat before it shows up in a PR. Give what it's based on: the language rule, the docs page or a known library that does the same. In the code, add a short comment with the reason and the reference (see code-comments).
- Cut a layer that has 1 caller and no reason to exist. Keep it when the platform's convention calls for it or a second caller exists. When you can't tell which side a layer is on, put both sizes in the findings and ask.
- Text the program shows its users goes through the platform's resource files when the project uses them or its ecosystem expects them, like `.resx` files in .NET or gettext catalogs, also when only 1 class reads the files.
- Errors a caller branches on get their own types, even when only 1 place throws them, because a caller can't branch on a message reliably.
- Don't add a banned-API list, an analyzer or a test that scans the source to enforce a design rule unless the user asks.

## 5. Findings

- L, ports and new dependencies get a findings file at `$(git rev-parse --git-common-dir)/work-loop/research/<branch>.md`, named after the branch the read-back picked, with each `/` written as `-`. You write it at the research step, before the plan. It sits next to the house brief, where it can't be staged. Outside a repo it goes in the scratch folder. The form and an example are in [references/findings.md](references/findings.md). A plan agent of work-loop gets the path of the file in its spec and returns findings instead of writing the file.
- M puts the same parts, short, in the plan. S doesn't write findings.
- Chat gets at most 5 lines about what decides the plan. Each open decision goes through the question tool on top of those lines. Never paste the file into a message.
- Build the PR plan from the findings: the commits in order, how many there are, the size of each and the first failing test of each.
- Write each decision the user made into the findings in the user's words.
- At `autonomy: auto`, an open decision goes in the findings (the file, or the plan at M) for the user, and you go on with the work that doesn't depend on it.
