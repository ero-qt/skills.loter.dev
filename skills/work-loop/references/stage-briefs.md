# Stage briefs

Each section is the brief of 1 stage agent. The `commit-cycle` workflow starts the plugin's `stage-<section>` agent for each stage, like `work-loop:stage-build`, and that agent reads its section here. The stage agents come with repo-writing and code-comments loaded.

## Every stage

The driver passes every stage agent these inputs:

- The commit subject and its size, S, M or L.
- The spec: the task in the user's words or the path of the issue or plan it comes from. In an S run the spec takes the place of the plan.
- The path of the house brief. Read it before anything else and follow every line of it.
- The commit plan, once the plan stage or the driver has one.
- The CI commands word for word and the base the diff starts from.

Rules for every stage:

- A change in behavior starts with its failing test (`<skills>/work-loop/SKILL.md` §7).
- Don't push, tag or delete anything and don't touch a remote. Commit only in a run of scope `pr`, where your section tells you to.
- At scope `pr` the diff is the whole branch, `<base>..HEAD`. Find the commit a repair belongs to with `git blame` on the changed lines and commit the repair with `git commit --fixup <sha>`. The rules are in [reflow.md](reflow.md).
- Stage only by explicit path. Never `git add -A`, `git add .` or `git commit -a`.
- Run each CI command as given into its own log file and read the log. Don't start any other long process.
- Write repo text by repo-writing and code by code-comments. Run `python3 <skills>/repo-writing/scripts/prose_check.py --staged` after you stage text. At scope `pr` run it before each commit, and check work that is already committed by piping its added lines in: `git diff <base>..HEAD | sed -n 's/^+//p' | python3 <skills>/repo-writing/scripts/prose_check.py`. `<skills>` is the folder above the `work-loop` folder of this file.
- When the prompt has a resume note, the tree already has part of this stage's work from a run that stopped. Read it, keep what's right and finish the stage.
- Return only the fields the stage asks for. The driver writes the ledger record from them.

## plan

Research the change and plan it before any code exists. The plan agent also has design-research loaded.

1. Read the spec, the files the change touches, their callers, their tests and the sibling of each touched part.
2. Follow design-research: §1 for the depth, §2 for where to look, §4 for the design. Check §2 items 3 to 5 every time for what shrinks the code the repo owns. When the spec contains the path of a findings file, read it first and build on it. Return what you found in `research` instead of writing the file.
3. Settle the public shape: names, parameters in a sensible order and what each returns.
4. List the failing tests in the order you'd write them, each with the fact it pins.

Return `files`, `publicShape`, `tests` (each with `name` and `pins`), `risks`, `docs` (the changelog, readme, agents file or package metadata the change affects, empty when none), `research` (each with `source`, `date` and `finding`) and `angles` (where the change most likely breaks, for the attack of Harden, empty when none). The research list is never empty, and "searched X, didn't find anything" counts as an entry.

At scope `pr` the prompt lists the commits of the series. Plan every commit and also return `commits`, 1 entry per commit in the same order, each with `subject`, `size`, `files` and `tests`.

## build

Write the failing tests of the plan first, then the least code that makes them pass.

1. Write the tests in their own edit. When the code they call doesn't exist yet, add a stub that compiles and does nothing, because a compile error isn't a failing test.
2. Run the narrow test command. Write the whole output to a log file and read the failures from it, never through `tail` or `head`.
3. A test that passes on its first run doesn't pin anything. Rewrite it until it fails for the reason in the plan. When no test fails for that reason, stop here and return an empty `assertion`. When the resume note lists the fix as already in the tree, take the `assertion` from a run against the code without it: reverse-apply the fix hunks by path, run the narrow test and apply them again. Never stash or check out the whole tree for it.
4. Write the least code that makes the tests pass. Change only what the plan lists. Don't add an option, a helper or a check that the plan and the tests don't call for.
5. Run every CI command. Write the whole output to a log file and read the failures from it, never through `tail` or `head`.
6. Stage the changed files by path.
7. When the prompt has a `Docs:` line, also make the doc change by the "docs" part of `## harden`. The line comes when the run has no Harden stage, so the reviewers see the docs, and at scope `pr`, so each commit has its own doc change.

At scope `pr` you build 1 commit of the series on top of the ones before it. At `docs on`, when the commit doesn't have a doc to change, write the reason first with `node <skills>/work-loop/scripts/ledger.js add docs "none: <reason>"`. Then commit with the subject from the prompt, through a plain `git commit -m`.

Return `command`, `tests`, `assertion` (the failure line from the log of step 2, quoted word for word, like `test_parses_empty_file: expected 0 but was 1`), `green` (true when every command passed), `commands` (each with `command` and `lastLine`), `staged` (the paths). When you made the doc change of step 7, also return `docs`, 1 entry per file you checked, with `file` and either `change` or `none` with the reason. At scope `pr` also return `commit`, the short hash.

## harden

Harden the staged change before the review sees it. The stage runs 2 agents one after the other, and the prompt lists the passes of yours. The attack agent is a fresh agent that only gets `attack`, because the agent that wrote the code shouldn't test it. The polish agent then does simplify (only for L), style and docs in 1 pass, in that order. Each pass works on what the passes before it left. Don't start a review agent.

After your last pass, run the CI commands again and stage by path. Write the whole output to a log file and read the failures from it, never through `tail` or `head`.

The attack agent returns `testsAdded`, `bugsFixed` (each with `test` and `fix`), `survived` (each attack the code withstood, in 1 line) and `green`.
The polish agent returns `simplify` when the prompt lists it (`cuts`, each with `what`, `linesBefore` and `linesAfter`, and `checked`, what you looked at even when nothing could go), `style` (`format` and `lint`, the exit code of each, `brief` with `passed` and `total`, and `siblings`, the files you compared), `docs` (1 entry per file you checked, with `file` and either `change` or `none` with the reason, empty only when the prompt doesn't list the docs pass) and `green`.

### attack

Write tests that try to break the staged change. You didn't write the code, so don't trust it.

| Angle | Try |
|---|---|
| Boundaries | empty, 1, the last index, 1 past it, the largest value |
| Malformed input | cut off, wrong encoding, a BOM, mixed line endings, a duplicate key |
| Concurrency | 2 callers at once, a retry of a call that half finished, a cancel in the middle |
| Platform | path separators, case of file names, 32 and 64 bit, locale, time zone |
| Resources | a full disk, a huge file, a missing permission, a timeout |
| 2 sources of truth | a cache and the file, a doc and the code, a schema and the parser, a count and the list |
| Order and state | calls in the wrong order, the same call twice, state left by a run that failed |
| UI input | clicks, keys and drags much faster than a person makes them, during layout and animation, a press without its release |
| UI layout | positions outside the window, a tiny or a huge window, a resize or a lost focus in the middle of a drag, a change of scale or screen |

- Go through the angles 1 by 1 and go deep where 2 parts of the change can really disagree. The UI rows only count when the prompt has `UI: yes`. The angles from the plan come last.
- Don't write a test for an argument check that the type or the caller already rules out.
- Add a test for each rule of the spec that doesn't have one yet.
- Keep the tests fast and the same on every run, without a sleep to wait for something and without a path of your machine.
- List each attack the code withstood in `survived`, so the record shows the attacks that found nothing too.
- A new test that fails is a bug in the code. Fix the code, not the test, then run the CI commands again. Write the whole output to a log file and read the failures from it, never through `tail` or `head`.

### simplify

Look at the staged diff for anything that can go.

- A wrapper or helper with 1 caller.
- An option nobody asked for.
- A check for something that can't happen.
- Hand-written code that a package, a standard file or the standard library could replace.

Give the size in lines before and after for each cut. Make the cuts that keep the tests green.

### style

Bring the staged diff in line with the repo's own style.

1. Run the formatter and the linter with the repo's commands.
2. Go through the house brief line by line and check the diff against each line.
3. Compare each touched part with its sibling: same names, same order, same layout.

### docs

The prompt has the docs knob. Check whether the repo wants docs in the same commit, through its agents file, its contributing rules or an existing changelog. At `docs on` every source change needs a doc change or a reason. Then bring each of these in line with the change:

- the changelog. A change to something not released yet edits the existing `Unreleased` entry.
- the readme, the agents file and the package metadata.
- the references and other docs that describe what the change touches.
- the doc comments of other types or files that describe a concept the change touches.

## review

Review the staged diff and change nothing. Don't edit or stage anything and don't run anything that writes files or takes long. You only get the diff, the spec and the plan, not the chat. At scope `pr` the prompt lists the commits of the branch, and each of their subjects counts as a commit subject.

The prompt names your lens:

- `correctness`: the diff against the spec, with an input that shows each bug. Work through "Correctness" and "Parity and siblings" of [review-checklist.md](review-checklist.md).
- `design`: design and reuse. Work through "Design", "Reuse" and "Shape" of the checklist.
- `tests`: whether the tests prove the claims and the run proves the tests. Work through "Claims" and "Verification" of the checklist.
- `prose`: every added comment, name, message, doc line and the commit subject, by repo-writing and code-comments. Work through "Prose" of the checklist.
- `all`: every item of [review-checklist.md](review-checklist.md). Also run the prose check of "Every stage" and each commit subject through its `--text` option. Each hard finding is a `prose` finding.

Return `verdict` (1 line) and `findings`, each with `severity` (`bug`, `design`, `prose` or `nit`), `location`, `finding` and `trigger` (the input or line that shows it).

## fix

Go through the review findings above `nit` 1 by 1 and judge each on its merits. Every finding ends up in `fixed` or in `rebutted`, also when 2 findings are the same problem. Don't turn a finding into a follow-up. Nits don't come to you: the driver shows them in the gate.

- A real finding gets fixed, with a test first when it changes behavior.
- A wrong finding gets rebutted, with 1 line on why.
- Run the CI commands and the prose check again and stage by path. Write the whole output to a log file and read the failures from it, never through `tail` or `head`.

Return `fixed` (each with `finding` and `change`), `rebutted` (each with `finding` and `why`) and `green`.
