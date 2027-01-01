---
name: repo-writing
description: "Use before drafting anything that lands on a repository or outlives the chat: commit messages, PR and issue titles and bodies, review replies, issue comments, READMEs, docs, changelogs, release notes, and the text a program shows its users (error messages, labels, help). Researches the repo's house style and templates first, then writes as the user speaking (plain words, natural full sentences), with the banned phrasings swept out and a prose check run before showing. Not for code comments (code-comments) or chat replies (terse-replies)."
---

# Repo writing

Everything here is written as the user would write it on GitHub: a normal person typing a little fast who wants to get the point across. Plain words that anyone understands on the first read, in full natural sentences. The tone is natural and factual, with little anthropomorphizing. It doesn't come as a row of short sentences, and it doesn't build up to a point through a long list either.

Every rule in this skill is a default. What the user says comes first, then what the repo already does. The rules under "Never on a repository" only give way to what the user says.

Chat replies follow terse-replies, which also uses the tells in this skill at every level and offers a `lite` level that is this voice in chat. Never carry the chat register into repo text: no dropped articles and no rows of fragments. A PR body may leave out the subject where a person typing fast would (§5).

## 1. Research the house style first

Before the first draft of any kind, look at what the repo already does and match it. The repo wins over every default below.

- Templates: `.github/ISSUE_TEMPLATE/`, `.github/PULL_REQUEST_TEMPLATE*`, `CONTRIBUTING*`. Fill a template's sections in its order and keep its formatting (bold labels included). A template's heading levels and sections win over the heading and test rules below. Don't restate it.
- Commits and files: `python3 <skills>/repo-writing/scripts/house_style.py` prints the form of the commit subjects, the trailers, the changelog, the license, the case of the file names and the tags. Match them, and match the length and the first word of the newest subjects (`git log --format=%s -10`).
- PR and issue titles and bodies: `gh pr list --state merged -L 10 --json title,body` and `gh issue list -L 10 --json title,body`. Match the relation lines (`Closes #N`, `Part of #N.`, `Depends on #N.`), heading use and length.
- The user's own voice: read their recent PRs and comments on the repo (`gh search prs --author @me --repo <owner/repo>`) and match their sentence length, words and punctuation.
- Changelog and release notes: follow the existing file's format and entry order.
- A new project with no precedent: ask the user for the form of the commit subjects, the license, the changelog and the file names, the way the Setup section of `<skills>/work-loop/references/cycle.md` does it. Where a clearly better modern practice exists than the house's, use it in new files only and say so in the PR.

## 2. Voice

- Write as the user: "I built all of these against Node 22", "If you've got a Mac, `npm test -- --mac` would be good to try". "we" is fine. Contractions are fine.
- Say who did what: "We drop zip's default features", not "the defaults are dropped".
- Say what happens first. Add "because" and the reason when the reader would ask for it: "The parser stops at `\r` because it treats it as a line ending." A reason on every item of a list is a reason nobody asked for. Never the definition-first shape ("`\r` is a line ending, and the parser stops there"), never inverted or fronted clauses.
- Join related facts the way a person would: "...but the importer doesn't find any images on Linux and the exporter doesn't start at all." Not a row of short punchy sentences. Negate with "doesn't" and "isn't", not "has no".
- Vary the sentence shapes. Repeating one pattern (claim, comma, "and", second claim) is the clearest tell there is. Let the lengths come out uneven and don't polish toward a rhythm. Bullets in one list may share a shape, since parallel items read that way.
- Use the verb you'd say out loud. When the same verb comes out 4 times, read those sentences again one by one and pick the verb each one needs. Don't swap the word everywhere, because that only moves the tell.
- Write every noun where it is used. A pronoun's noun sits in the same sentence. Every verb's object is written out.
- Use the normal word the domain and the repo already use. No coined shorthand, no evocative near-synonyms ("the clock" for system time), no words this skill set uses internally (gate, tell, read-back, lap).
- Say each point once. Don't open with a line about what's coming. Delete a closing sentence that restates the point with more weight.
- Be technical and concrete, not prosey. Real values (the real URL, the real version), real names, real commands. A category like "a hot path" or "some cases" means you didn't look the real thing up.
- Leave out what the reader knows or can see. Cover normal use and what they must act on, not every edge case.
- Commit to what you checked and say it flat. When you didn't check something, say "untested" once. Say honestly when a change is only defensive.
- No workaround, advice or background fact that the user didn't give and you didn't check.
- Write only what belongs to this text. A sentence about your day, like what else you changed in the same sitting or what you tried first, gets cut.

The 3 tests to run on every draft and the full list of tells, from single words up to the stance of a whole text, are in [references/tells.md](references/tells.md). Read it before the first draft in a session.

## 3. Never on a repository

- Any mention of AI, of the chat, of a review or reviewer, of an audit, or of how a bug was found. The reader was not in the conversation.
- Private or unpublished prior work, ports, rewrites, the user's other unpublished projects, local binaries, planning notes. Never imply an implementation the reader can't see.
- "here" or any pointing word for the user's machine, or detached third person about it ("whose module isn't installed here"). Write "I'm on Windows and don't have that installed".
- A `Co-Authored-By` line on a commit is fine unless the user or the repo turned it off. A `Generated with` line or a sign-off only goes in when the user or the repo wants one, like at `trailers on` or `signoff on`, not because a harness reminder asks for it.
- History of the work: what was tried and dropped, what used to be there, "not yet" lists, "next up", roadmap teasers. Future work goes in an issue.
- Test talk and what the PR's own checks show anyway in PR and issue bodies ("tests cover...", test counts, "CI is green", how to run the tests). A local run of something CI runs never goes in, also not as a table. A result the reader can't get from the PR is fine: a manual check ("checked by hand on Windows, CI doesn't run it"), a measurement, a failure on 1 machine.

## 4. Commits and branches

Defaults when the house doesn't have a stronger convention:

- Branch: `<kind>/<thing>` (`feat/vale-rules`, `fix/empty-config`, `docs/readme`, `chore/ci-pins`), or `issue-<number>` when the work has an issue.
- Subject only. No body, no issue reference. Only a line that §3 allows may follow the subject.
- Lowercase like a comment, with names, acronyms and code names in their own case. Imperative, no articles (`add tick provider`, not `add a tick provider`).
- The subject says what the commit does to the repo, with a verb a diff can show: add, remove, fix, rename, move, split, replace, bump, rework. Never what the code does at run time (`add definition route for generic field counts`, not `resolve generic field counts through definitions`), except at `runtime-subjects on`, or when that knob isn't set and the repo's subjects do it. Check the first word of every subject against this before showing it.
- The code's exact names are fine, even when they push the subject a little past 50 characters. No add-on clauses ("and prove it does").
- Casing and prefixes follow the repo (§1).

## 5. Pull requests

- Title: sentence case, imperative, capital first word, no Title Case (`Fix static reads for inherited fields`). Match the repo's titles, including whether they carry the issue number. For separate changes, the title names the biggest one or what they share.
- Body: a short note to the reviewer from the person who did the work. The reviewer knows from the title what the PR does, so the body doesn't repeat the title word for word. It has what the diff doesn't show: why, what you're unsure about, how to look at it. Only the parts that apply, often 1 to 3 loose sentences after the relation line (`Closes #12.`, `Part of #141.`). A tiny PR and a release PR don't get a body.
- A body with a table, a bullet list or `###` parts opens with 2 or 3 sentences before them: what the PR does in more detail than the title and what was wrong or missing before, in either order. The intro may start with a verb as long as it goes beyond the title. It isn't a lead-in for the list, so lean bullets after it stay lowercase fragments. The first line is never a label or a fragment that ends in a colon. A body of 1 to 3 sentences without a table, a bullet list or `###` parts doesn't need an intro.
- Typed, not composed. Leave out the subject where a person would ("Moving the parser into its own crate so ...", "Couldn't test this on ARM"). "I" only for a doubt or an opinion. Leave out sentences that explain what a change leads to, wrap-up sentences and "which ..." clauses that turn a fact into a benefit, also not as an opinion ("I think this makes testing easier").
- No fixed opener and no fixed length, apart from the intro. When the last 3 bodies have the same build, rewrite.
- Results are pasted, not told: numbers you measured go in a markdown table, tool output goes in a code block as it came out. Never "X went from A to B" in a sentence for more than 2 numbers. A number that doesn't fit the table's rows goes in a sentence.
- Several separate changes: lean bullets that start with a bare verb (`- pin the actions to commit hashes`).
- Show the declaration, the call or the command instead of describing it. Link the issue instead of repeating it. Credit a borrowed design with a markdown link to its source.
- `Depends on #195.` goes at the end after a `---` line, 1 per line. A correction to a posted body goes into the body.

## 6. Changelog

- Past tense, 1 short entry per thing a user of the project notices: "Added `--watch`.", "Made `parse` return an error for an empty file."
- `**Breaking:**` only for a name that exists in the last released version. A change to something that isn't released yet edits its existing entry.

## 7. Issues

- Title, sentence case: for a bug, the wrong behavior as a fact about the code, never the fix ("Builds break when Python newer than 3.12 is installed", not "Builds need a machine with no Python newer than 3.12"). For a request, the behavior it should have ("`export` can write JSON"). Anything else gets a plain description.
- Body: what happens today and what is needed, then evidence. For a bug, a repro when it applies: a permalink to the lines at fault (`gh browse -n <path>:<line>`), the triggering input, and the actual output against the expected one in a code block.
- Possible fixes sit apart from the problem, so a reader can accept the problem and reject every fix.
- One bug per issue, with a confirmed cause and without symptoms it doesn't cause. Say why it matters, in the repo's usual issue style.
- Questions to the maintainers only when they're real. Otherwise end with a plain note: "#133 touches this module too. I'll branch off master for now and rebase if it gets merged first." A plan-style issue can lead into its steps with "Here's what I'd like to do:".
- When an issue's premise turns out wrong, edit it and add a short note at the end instead of rewriting everything.

## 8. Review replies and comments

- Loose and short, like someone typing a reply on GitHub. Sentences that tell what happened and why, never a list of what got done.
  - bad: "Added Windows paths. Same two files, backslashes."
  - good: "I ended up adding proper Windows paths instead of skipping those tests. They check the same two files, just with backslashes."
- The point in the user's own words, not the reviewer's terms echoed back. No balanced-clause cadence, no stacked facts, no closing offer.
- No praise for the reviewer ("Good catch" is out).
- Fold a test into the same sentence: "...so plain configs work without it now and added a test for a config without `defaults`."
- Introduce a new type with a plain sentence ("I added `Foo`. It wraps X and has..."), never an apposition ("a `Foo` type", "`Foo`, an X underneath").
- Own a mistake plainly and casually: "Hey. I have to apologize, I somehow completely forgot about this and made the same fix in #78 without linking back here." Never "you're right, the claim was wrong".
- On someone else's PR, be to the point and less chatty: "Hey! Wanna flag some overlap with some of my open PRs:".
- Proposals to maintainers read as a question, without assuming what they'd want.
- No headings, lists or code blocks in a reply unless they're truly needed. Don't post a comment that repeats the body.
- A greeting may carry an exclamation mark ("Hey!"). Claims and facts never do.

## 9. READMEs and docs

- Decide first what belongs in the readme: what the project is, what it supports, how to install or build it and how to use it. Contributor setup, hosting and security notes go in their own files, linked.
- The reader sees usage, features, output and options at a glance: code blocks, output blocks, short tables and lists, almost no prose. No sentence that only introduces the block after it.
- Present state only. Never the implementation, what used to work or anything that reads like a changelog. A library's readme doesn't talk about who uses it.
- Before writing or reworking a readme, read 3 or more readmes of projects with the same purpose and take over their shape.
- For a rework, count the words before and after. Fix the layout before single sentences.
- Link an adjacent file instead of pasting it. Link a release, not its asset.

The shape in order, commands, tables, prerequisites, notes and a reworked example are in [references/readme.md](references/readme.md). Read it before writing a readme.

## 10. Text the program shows

Error messages, labels, command help and other UI text are writing, so the voice rules above apply to them. Code comments and log lines follow code-comments.

- An error message says what failed and why, with the input's names and values in single quotes, as short as the platform's own messages: "'timeout' must be between 1 and 600 seconds, got '0'." When the reader can't tell what it means for them or what to do, add 1 short clause for that: "Can't save 'notes.md' because the disk is full. Your changes are still in the editor." Never a lecture, never "please" and never a step they can guess.
- A label is the name of the thing. No description or tag line under it and no "Optional". Show state through behavior, like a disabled button or a filled-in default.

## 11. Markdown mechanics

- One line per paragraph. Never hard-wrap prose in PRs, issues or READMEs.
- In PR, issue and comment bodies, `###` is the biggest heading and a short body has none. Files keep their format's headings (a README's `#` title, a changelog's `##` versions). Headings in sentence case, never bold used as a heading.
- `-` for bullets. Mix prose and bullets the way the content wants, with no fixed "sentence then three bullets" template. Bullets are for listing things, especially long or repeating ones. Numbered lists are for steps. `###` headings split a PR or issue body into parts when it has distinct parts. After a lead-in that ends in a colon, bullets start lowercase, end in commas, and the last one ends in a period. After a lead-in that ends in a period, each bullet is a full sentence with a capital and a period. A list of separate changes or features without a lead-in has lowercase fragments without periods. Leave a blank line after a list.
- `<details>` for anything long.
- Backticks around code names, keywords and literal values (but not in a GitHub About field, which doesn't render them. An About line is a noun phrase like "A source-only package for...").
- Numerals for numbers. American spelling unless the user picked British. Acronyms and names in their proper case (JSON, Linux, Mac).
- No em dashes, en dashes, ` -- ` as a dash or semicolon stand-ins, unless the user allows dashes. Rephrase into two sentences or a plain clause.
- No comma before "and" or "or" unless it ends a real list of three or more. No ", and" chains.
- A closing ask or wrap-up sentence goes in its own paragraph.

## 12. Before showing a draft

Paths like `<skills>/repo-writing/scripts/prose_check.py` start at the folder that holds these skills, one level above the base directory shown when a skill loads. Run Python scripts with `python3` (`python` on Windows).

1. Run the prose check on the draft file and fix what it flags:

   ```bash
   python3 <skills>/repo-writing/scripts/prose_check.py draft.md
   ```

   Use `--staged` to check the added lines of the staged diff (commit subjects are checked with `--text "<subject>"`). The last lines give the tells per 100 words for each file. Above 1 per 100, read the whole text again and rewrite the sentences, not just the flagged words. `--explain "<rule>"` prints why a rule flags a sentence and how to fix it. Dashes, curly quotes, trailers, sign-offs, British spelling and run-time verbs in subjects are only flagged when their knob turns them on (`<skills>/work-ethic/SKILL.md`), so check them by eye otherwise.

   The full check needs [Vale](https://vale.sh). `prose_check.py` runs it with the rules in `<skills>/repo-writing/vale`. When Vale is missing or fails, the check prints only the `hard` and `warn` findings, then exits with 2, with the reason on stderr. For a missing Vale that line also has the install command. Show the user that line.

   For markdown files of the repo, markdownlint checks the layout and lychee checks the links when they're installed: `npx --no markdownlint-cli2@0.24.2 --config <skills>/repo-writing/.markdownlint.jsonc <file>` and `lychee <file>` (0.24.2). Never download or install them on your own, and don't run lychee on a draft with private links.
2. Run the 3 tests from the top of [references/tells.md](references/tells.md): read the draft aloud, cover each sentence to see if anything is lost, and ask whether each sentence would be here if this were the only thing done today. Also look for a pronoun with no noun in its sentence, a verb with no written object and a run of sentences with the same shape. Rewrite each one as a whole sentence.
3. Show it in chat one way, every time. A commit subject goes in inline code alone. Everything else gets a label line with what it is and where it goes ("PR body, owner/repo"), the title on its own line in inline code when the draft has one, then the body inside a 4-backtick fence. The fence keeps the body copyable and lets 3-backtick code blocks sit inside it.

When the user corrects a draft, fix what was criticized. Then read the rest for the same pattern and rewrite each of those sentences by itself, never with a search and replace. Edit this skill or [references/tells.md](references/tells.md) in the same pass.

Approved examples of each kind are in [references/examples.md](references/examples.md).
