# Tells

## How natural text reads

Write it the way you'd say it to someone who works on the same code.

- Start with who does what. Then "because" and the reason, if the reason isn't obvious.
- Use the verb you'd say out loud. If the same verb came out 4 times, read the sentences again one by one. Don't swap the word everywhere.
- Use the real thing: the value, the number, the name. A category ("a hot path", "some cases") is a sign you didn't look it up.
- Join facts with and, but, so and because. Use contractions. Negate with "doesn't" and "isn't".
- Let sentences come out uneven. A long one next to a short one is fine. Don't polish toward a rhythm.
- Say each thing once and stop. Don't write an intro about what's coming or a last line about what it meant.
- Leave out what the reader knows or can see. Cover normal use and what they must act on.
- Commit. If you checked it, say it flat. If you didn't, say "untested" once.
- Write only what belongs to this text. If a sentence is about your day, like what else you did or what you tried first, cut it.

Run 3 tests before you show the text:

1. Read it aloud. Rewrite any sentence you wouldn't say as the one you would.
2. Cover a sentence. If nothing is lost, delete it.
3. Ask whether the sentence would be here if this were the only thing done today.

## What a tell is

A tell is a habit of generated text that shows up more often than a person would write it. One flagged word doesn't prove anything. A text full of them reads as written by a model, even when every fact in it is right.

- Fix the sentence, not the word. Swapping a flagged word for its neighbor only moves the tell. Banning words one by one makes the text worse. Say the sentence out loud and write the one you'd say.
- `prose_check.py` counts and points. A person reads the text and decides. A clean check doesn't mean the text is good.

Tells change with each model generation, so the word lists stay short and most rows are about how a sentence or paragraph is built.

The Check column lists the rules of `scripts/prose_check.py` and the Vale rules in `vale/styles/Tells` that flag a row. The names of the Vale rules start with `Tells.`. `prose_check.py --explain "<rule>"` prints the row for a rule. "reader" means only a person catches it. The rules for dashes, trailers, sign-offs, curly quotes, British spelling and run-time verbs in subjects only run when their knob turns them on (see the Knobs section of `<skills>/work-ethic/SKILL.md`).

## Word

| Tell | Why it reads wrong | Bad | Good | Check |
|---|---|---|---|---|
| Style and insider words | They're picked for how they sound or come from the writer's own notes. Nobody says them to a coworker. | "a robust retry", "leverage the cache", "the older lineage", "vendored", "corpus" | "retries 3 times", "use the cache", "libfoo.so.2", "copied into the repo", the plain word | `jargon or sales word` |
| Filler | The sentence says the same without it. | "simply run", "basically", "actually", "obviously" | delete ("just" and "honestly" are fine in a casual voice, as in "I can just remove it") | `filler word` |
| Copula dodge | A plain "is" or "has" got dressed up. | "`Cache` serves as a store for parsed files", "boasts 3 modes" | "`Cache` keeps the parsed files", "has 3 modes" | `copula dodge` |
| Code that talks or thinks | Code reads, returns, checks, finds and throws. It doesn't know, want, say, claim or refuse anything. | "the parser knows the width", "stops and says so", "the header tells it the size", "the server refuses the file with a message" | "the parser reads the width from the header", "stops and prints an error", "reads the size from the header", "the upload fails with `file too large`" | `code that talks or thinks`, `'says' for code or output`, `Tells.ThingSpeaks` |
| "gives" for what code returns | It's a near-synonym picked for sound. Code returns, prints or writes. | "what the lookup gives", "the call gives a list" | "what the lookup returns", "the call returns a list" | `Tells.Gives` |
| "walk" for going through a list | Nobody walks a table. | "walks the entries", "a walk over the tree" | "goes through the entries", "enumerates the tree" | `Tells.Walk` |
| Verbs picked for sound | Each one is a near-synonym of a plain verb. | "every match must name one file", "what a build holds", "releases carried the manifest", "lands on the default settings" | "point at the same file", "what a build contains", "releases came with the manifest", "uses the default settings" | `'name' as a verb`, `'hold' or 'held'`, `'carry'`, `'lands'` |
| Metaphor nouns | The concrete thing is missing. | "owns the seam", "the root", "a hole in the scan", "stands on the loader" | "the plugin list and the symbol table", the real name | `'told by' or 'stands on'` |
| Same verb in every sentence | A verb that repeats in sentence after sentence reads as generated. It's most often "has", but "has" is still fine where you'd say it. | "This repo has 3 packages. `core` has the parser. `cli` has the command line." | the verb you'd say for each sentence: "This repo contains 3 packages. `core` is the parser and `cli` has the command line." | `same verb in many sentences` |
| Spelling and case | Numbers, names and spelling that a person in the field writes another way. | "thirty two bit", "favour", "json", "linux" | "32-bit", "favor", "JSON", "Linux" | `spelled-out number`, `British spelling` |
| "here" for the user's machine | The reader isn't on your machine. | "it works here", "on this machine" | "it works on my machine", "I'm on Windows" | `'here' for the user's machine` |

## Phrase

| Tell | Why it reads wrong | Bad | Good | Check |
|---|---|---|---|---|
| Clipped negation | It's written register. In speech people say "doesn't ... any". One of them is fine. It turns into a tell when it's the usual way a text negates. | "the repo has no `samples/` folder", "the search finds nothing", "shares its config with no other service", "needs no setup", "a helper that nothing calls" | "the repo doesn't have a `samples/` folder", "the search doesn't find anything", "doesn't share its config with any other service", "doesn't need any setup", "a helper that isn't called anywhere" | `clipped negation`, `Tells.ClippedNegation` |
| Negation as the subject | The sentence starts with what isn't there. People start with the thing. | "No job runs twice.", "Nothing in the folder uses the script.", "Neither test writes a file." | "The jobs don't run twice.", "The script isn't used anywhere in the folder.", "The 2 tests don't write any files." | `Tells.NegationSubject` |
| "X of Y" where people say a compound | It's the written-out form of a name everybody shortens. | "the settings of the editor", "add config of the linter" | "the editor settings", "add linter config" | reader |
| Possessive on a thing | A table, a list or a file doesn't own anything. | "in the table's order", "the list's first entry" | "in the order listed below", "the first entry of the list" | `Tells.ThingPossessive` |
| Adverb in the written position | "only" and "also" sit where a person wouldn't say them. | "supports only Linux", "runs on tags only", "reads also the header" | "only supports Linux", "only runs on tags", "also reads the header" | `Tells.AdverbPosition` |
| Formal connective at the start | People join sentences with and, but, so and also. | "Additionally, it caches the result." | "It also caches the result." | `formal connective` |
| Framing | It announces a fact instead of stating it. | "Note that the port is fixed.", "one trap worth knowing", "it's important to" | "The port is fixed." | `framing phrase` |
| Significance claim | A general truth stands where the concrete fact belongs. | "a common pain point", "plays a key role", "every plugin hand-rolls this" | what the code did or lacked: "broke 2 releases", or cut it | `significance claim` |

## Sentence

| Tell | Why it reads wrong | Bad | Good | Check |
|---|---|---|---|---|
| Participle tail | A 2nd claim gets glued on with no subject of its own. | "It retries, ensuring delivery." | "It retries until the server answers." | `participle tail` |
| Contrast frame | It knocks down a claim nobody made. | "This isn't a cache, it's a ledger.", "not just fast but safe" | "This is a ledger." | `contrast frame` |
| Triad | 3 items because 3 sounds complete. | "fast, safe and correct" | the 1 item that matters, or a real list of names | `triad` |
| Fact first, action last | The reader waits for the point. Speech starts with who does what. | "Since the tests crash without a display, the Linux run gets one.", "`\r` is a line ending and the parser stops there" | "The Linux run gets a display because the tests crash without one.", "The parser stops at `\r` because it treats it as a line ending." | `fronted clause` |
| Decision packed into 1 breath | "X, because A and B" reads like the summary of a design. | "Reads now format lazily, because failures are common and formatting is slow." | "Failed reads don't format their message unless you ask. Formatting made them about 100 ns slower." | `decision packed into 1 sentence` |
| Dramatic short sentence | A short sentence that is just the next fact is fine. The tell is a short sentence set up for effect after a long one. | "The importer went through every folder, read each file twice and checked every header against the schema. It found nothing." | "The importer read every file twice and didn't find a broken header." | reader |
| Colon setup | It builds up to a reveal. | "The result: faster builds." | "Builds got faster." | `colon setup` |
| Hidden verb | The action hides in a noun. | "performs validation of the input", "provides support for TOML" | "checks the input", "supports TOML" | `nominalization` |
| Clause tacked on with ", and" | A 2nd clause with its own subject hangs off a sentence that was already done. Deleting the comma or cutting it into 2 short sentences keeps the tell. A list with ", and" before its last item is fine. | "Here's the setting, and that's the important bit.", "The reader checks the cache, and the writer does something else.", "Everything is merged, and #172 fixed X" | say how the 2 facts relate ("Everything is merged because #172 fixed X"), give the 2nd fact its own sentence when it's its own point, or cut it | `clause after ', and'`, `Tells.CommaAndClause` |
| Short "so" tail that sounds like a benefit | A few words after ", so" wrap the sentence up like a slogan. The real reason is longer or missing. | "Caches the index, so every search is fast." | "Caches the index. A search without the cache reads all 40,000 files again." | `Tells.SoTail` |
| An action as a countable noun | A verb got turned into a thing that then does something. Say who does what, with "if" or "when". | "A save that finishes within 1 second still shows the dialog.", "waits for the file's load", "starts the archive's read itself" | "The dialog still shows up when saving takes less than 1 second.", "waits until the file is loaded", "reads the archive itself" | `Tells.ActionNoun`, `Tells.VerbAsNoun` |
| "The build" as the actor | The step isn't a thing that acts. Use the verb form. | "The build puts the output in `dist`.", "The install needs Node 22." | "Building puts the output in `dist`.", "Installing needs Node 22." | `Tells.BuildActor` |
| A file as the subject | A file doesn't have, list, say or cover anything. Say where the thing is. "has" elsewhere is fine. | "`setup.md` has the steps.", "`notes.md` lists the licenses." | "The steps are in `setup.md`.", "The licenses are in `notes.md`." | `Tells.FileSubject` |
| Packed apposition | Facts get wedged between commas in the middle of a sentence. A person uses a parenthesis and starts a new sentence. | "on Ubuntu 24.04, the runner's version, with the cache, the lint and the tests" | "on Ubuntu 24.04 (same version as the CI runner). Lint and tests pass." | reader |
| A reason nobody asked for | Every item gets its own "because". | a list of 5 tools, each with why it's needed | the 5 tools, linked, with their versions | reader |
| "one" for a noun | A pronoun stands where the noun belongs. | "types that end with one", "the newer ones" | "types whose name ends with a role noun", "the newer builds" | `'one' as a pronoun` |
| Dropped noun, bare pronoun, missing object | It's compressed past what a reader can follow. | "with it cleared", "to find the manager", "and its tool says" | "after the cache is cleared", "to find the session manager", the full clause | reader |
| Passive with no actor | Nobody does anything. | "the defaults are dropped" | "We drop zip's default features." | reader |
| Apposition for a type | It introduces a name with a label. | "a `ManagedString<N>` type", "`Foo`, an X underneath" | "`ManagedString<N>`", "I added `Foo`. It wraps X." | `Tells.TypeApposition` |
| Lead-in colon or a tail after a range | Extra detail hangs off a sentence that was done. | "any 3.8 to 3.12 build, Linux or Windows, CPython or PyPy" | "any 3.8 to 3.12 build" | reader |

## Rhythm

| Tell | Why it reads wrong | Bad | Good | Check |
|---|---|---|---|---|
| Flat sentence length | Sentences a person writes vary a lot more in length. | 4 sentences of 14 to 16 words each | join 2 of them and leave 1 short | `flat sentence length` |
| Same skeleton in a row | The same template over and over: claim, comma, "and", claim, or the same first word. | "The cache keeps 10 entries. The reader checks it first. The writer clears it on save." | change the shape of every 2nd sentence | `same skeleton in a row` |
| Row of 1-fact sentences | Each sentence states 1 fact and stops, so the reader has to work out how the facts relate. | "The DLLs import `WaitOnAddress`. The x64 DLL also imports `ProcessPrng`. Windows 7 doesn't have them." | "Windows 7 doesn't have `WaitOnAddress` or `ProcessPrng`, so it can't load the DLLs." | reader |
| Uniform blocks | Layout by template: every paragraph 2 sentences, every bullet a bold label, a sentence and then 3 bullets each time. | 4 sections that each have 1 sentence and 3 bullets | a list for a list, a paragraph for a reason | reader |
| The same build in every text | Each PR body or comment comes out with the same opener and the same number of sentences. Put the last 3 next to each other. | 3 PR bodies that each open with a verb and follow with what changed and what that does | 1 that says why in a sentence, 1 that only links the issue, 1 with a short list | reader |
| Sibling lines in different forms | 2 lines that sit next to each other and do the same job read as 1 form. Inside a list the form repeats. Across texts it doesn't. | `# builds every target` next to `# 1 target` | `# builds every target` next to `# builds only this target` | reader |

## Flow

| Tell | Why it reads wrong | Bad | Good | Check |
|---|---|---|---|---|
| Announcing intro | It says a fact is coming instead of giving it. | "There are 2 things to know.", "This section covers the config file." | the first fact | `announcing intro` |
| Closing restatement | The point comes again, heavier. | "This keeps the build fast.", "Overall, ..." | delete it | `closing restatement` |
| Session context | The reader wasn't there. Would the sentence exist if this were the only thing done today? | "Every other repo gets the same file.", "no longer crashes", "now reads the header" in a comment | cut it, or say what the code does in the present | `history word`, `'now' in a comment` |
| Full coverage | The writer documents everything they wrote instead of what the reader needs. | 2 sentences on what happens when a variable isn't set, "and prints a line that lists them" | 1 clause, or nothing | reader |
| Padding and the obvious | Evidence or facts that add nothing. | "tested on Node 22.1 and 22.2", "nothing is released yet", "there is no construction from a string" | "tested on Node 22.2", or delete | reader |
| Absence or story framing | It sells the change instead of saying what it does. | "the missing piece", "adds what generators kept writing by hand" | "`codegen-kit` is a source-only package for writing generators." | reader |
| Follow-up pointer sentence | A 2nd sentence only points back at the 1st. | "That's the function where..." | fold it into the sentence before | reader |
| Lead-in for a block | A sentence describes what the command, table or output below it shows. The block already shows it. | "The command below builds the site and writes it to `out`." above a code block | the code block, with a short `#` note where a line needs one | `Tells.BlockLeadIn` |
| Tag line under a heading | A slogan follows the heading or the name of a control. The first screen of a readme gets 1 sentence about the project and that's the only place for one. | "## Export" followed by "Save your work in any format you need." | the heading, then the content | reader |
| Catch-all heading | The heading says that things are in the part, not which. | "Other changes", "Misc", "Also in here" | a heading for what the part is about | `Tells.CatchAllHeading` |
| A label that is a clause | A label got written as half a sentence. | "Things you need before you start:" | "Prerequisites:" | reader |
| A sentence in a column of commands | 1 cell explains while its neighbors are commands. | a full sentence in the Command column | a short pointer in the cell and a table of its own for the details | reader |
| Long table cell | A paragraph in a cell makes the whole row hard to scan. | a cell of 40 words that explains a whole option | a few words in the cell and the details in a paragraph under the table | `long table cell` |
| The end state instead of the change | A PR line describes how things are afterward or what it needs. A PR changes something. | "`parse` becomes the only entry point.", "Depends on the new resolver." | "Removes the other 2 entry points.", "Replaces the alias with the resolver." | reader |
| Run-time verb in a commit subject | Somebody who scans the log looks for what changed in the repo. A run-time verb describes how the program behaves and leaves out what the commit did to get there. | `make the parser fail on an empty file` | `add empty file check to the parser` | `subject with a run-time verb` |
| Composed, not typed | It reads like a paragraph of a paper: every sentence complete and balanced, each change followed by what it leads to. A person who did the work types it in a minute. | "Adds a retry for failed uploads, which improves reliability on flaky networks. The delay doubles each time, ensuring the server isn't flooded." | "Uploads died on the first timeout. Retries 3 times now, waiting 1, 2 and 4 seconds." | reader |
| Narrated results | Numbers told in sentences make the reader collect them. A table or the pasted output shows them at once. | "Cold start went from 1.8 s to 0.6 s and warm start went from 0.9 s to 0.3 s, while memory dropped from 210 MB to 140 MB." | a markdown table with a row per number, or the tool output in a code block | reader |
| What the checks show anyway | The reviewer sees CI and test status on the PR page. | "CI is green and all 214 tests pass.", "Lint passes." | delete it, keep a manual check or a measurement the PR doesn't show | reader |

## Stance

| Tell | Why it reads wrong | Bad | Good | Check |
|---|---|---|---|---|
| Hedge stack | It covers itself instead of answering. | "may potentially help in some cases" | "helps when the cache is cold", or "untested" | `hedge stack` |
| Validation and praise | It's left over from chat. | "You're right, the claim was wrong.", "Good catch" | "Whoops, I had that backwards.", or answer the point | `validation`, `praise for the reviewer` |
| Teaching tone | Messages and docs tell the reader what to do next when they can guess it. 1 short clause for what they can't guess is fine. | "Please ensure that the path exists.", "X requires Y, so install it and try again." | "X requires Y." | `teaching tone` |
| Exclamation on a claim | Emphasis a person doesn't use for a fact. A greeting like "Hey!" is fine. | "This makes it much faster!" | "This makes it about 2 times faster." | `exclamation mark` |
| Dash or semicolon stand-in | Models use these far more than people do. | `the scan — which ...`, `the scan; it ...`, `the scan -- it` | 2 sentences, or a plain clause | `em or en dash`, `double hyphen used as a dash`, `spaced hyphen used as a dash`, `semicolon in prose` |
| Markup decoration | Headings and bold far beyond what a short body needs. | "- **Performance:** ...", "## Big Heading In Title Case", `*` bullets | plain bullets with `-`, `###` at most in a PR or issue, sentence case | `bold label bullet`, `Title Case heading`, `heading bigger than h3`, `MD004` and `MD036` of markdownlint |
| Tool leftovers | Trailers, curly quotes and stray bytes come from tools, not people. | `Generated with ...`, curly quotes, a NUL byte | delete them | `trailer`, `sign-off`, `curly quote`, `NUL byte in a text file` |

## Review replies

| Bad | Good |
|---|---|
| "Returning None for them is the explicit exclusion, and the doc now says so." | "I updated the doc to say big-endian returns None." |
| "Added Windows paths. Same two files, backslashes." | "I ended up adding proper Windows paths instead of skipping those tests. They check the same two files, just with backslashes." |
| "Added a test." | "...and added a test for a config without `defaults`." |
| "You're right, the claim was wrong." | "Whoops, I had that backwards." |
| "That form is valid in newer versions of the tool." | "You're probably on an older version where that form is still valid." |
