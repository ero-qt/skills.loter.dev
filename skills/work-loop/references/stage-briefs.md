# Stage briefs

1 section = brief of 1 stage agent. Each work-loop workflow (`commit-s`, `commit-m`, `commit-l`, `pr-m`, `pr-l`) starts plugin's `stage-<section>` agent per stage, like `loter:stage-build`. That agent reads its section here. Stage agents come with repo-writing and code-comments loaded.

## Every stage

Inputs from driver:

- Commit subject and size, S, M or L.
- Spec: task in user's words, or path of issue or plan it comes from. Run without Plan (`commit-s`, `commit-m`): spec = plan: entry of PR plan.
- Path of house brief. Read first, follow every line.
- Commit plan, once plan stage or driver has one.
- CI commands word for word, diff base.

Rules:

- Change in behavior starts with failing test (`<skills>/work-loop/SKILL.md` §7).
- No push, tag, delete, no remote. Commit only at scope `pr`, per your section.
- Scope `pr`: diff = whole branch, `<base>..HEAD`. Find commit a repair belongs to with `git blame` on changed lines, commit repair with `git commit --fixup <sha>`. Rules in [reflow.md](reflow.md).
- Repo text by repo-writing, code by code-comments. `<skills>` = folder above `work-loop` folder of this file.
- No long process beyond chain's commands.
- Resume note in prompt: tree already has part of this stage's work from stopped run. Read it, keep what's right, finish stage.
- Return only fields stage asks for. Driver writes ledger record from them.

### Closing chain

Every writing agent ends with it: trivial work agent, Build, both Harden agents, Fix.

1. Linter, formatter, then every CI command as given, whole output of each into own log file. Read log, never through `tail` or `head`. Only with `Tests: affected` in prompt: narrow commands for touched area instead of CI commands. Prose check among CI commands waits for step 4. Run each command in foreground, timeout set to fit. No `sleep`, no command that only waits for another. End of your turn kills background commands, so split command too long for foreground. Can't split: run its part for touched area instead. Build and trivial work agent also report full command, last line `not run: over foreground limit: <command>`. `green` decided by what ran. Session that started you runs full command after last stage.
2. Red anywhere: fix code or tests, start again at 1. Stage nothing while red.
3. Stage by explicit path. Never `git add -A`, `git add .`, `git commit -a`.
4. Prose check (`python3 <skills>/repo-writing/scripts/prose_check.py --staged`), only here, never while building or testing. Fix what it flags. Fix touches code, like a test name: run affected tests again. Then restage and check again until 0 hard.
5. Hand off.

Can't get green: return `green: false` and `reason`, stage nothing more. What's staged stays staged. Run stops.

Review never runs it: read-only. Scope `commit`: hand back staged, never commit. Scope `pr`: chain before each commit, commit after prose check, committed work checked by `git diff <base>..HEAD | sed -n 's/^+//p' | python3 <skills>/repo-writing/scripts/prose_check.py`.

## plan

Research change, plan it before any code exists. Plan agent also has design-research loaded.

1. Read spec, files change touches, their callers, their tests, sibling of each touched part.
2. Follow design-research: §1 for depth, §2 for where to look, §4 for design. Check §2 items 3 to 5 every time for what shrinks code repo owns. Spec has path of findings file: read it first, build on it. Return findings in `research`, don't write file.
3. Settle public shape: names, parameters in sensible order, what each returns.
4. List failing tests in order you'd write them, each with fact it pins.

Return `files`, `publicShape`, `tests` (each `name`, `pins`), `risks`, `docs` (changelog, readme, agents file or package metadata change affects, empty when none), `research` (each `source`, `date`, `finding`) and `angles` (where change most likely breaks, for attack of Harden, empty when none). `research` never empty: "searched X, found nothing" counts.

At scope `pr`: prompt lists commits of series. Plan every commit, also return `commits`, 1 entry per commit in same order, each `subject`, `files`, `tests`.

## build

Failing tests of plan first, then least code that passes them.

1. Tests in own edit. Code they call missing: add stub that compiles and does nothing, because compile error isn't failing test.
2. Run narrow test command, whole output into log file (chain's log rule).
3. Test passing on first run pins nothing. Rewrite until it fails for reason in plan. No test fails for that reason: stop, return empty `assertion`. Resume note lists fix as already in tree: `assertion` from run against code without fix: reverse-apply fix hunks by path, run narrow test, apply back. Never stash or check out whole tree for it.
4. Least code that passes tests. Change only what plan lists. No option, helper or check plan and tests don't call for.
5. `Docs:` line in prompt: also make doc change by "docs" part of `## harden`. Line comes when run has no Harden stage, so reviewers see docs, and at scope `pr`, so each commit has own doc change.
6. Closing chain.

Scope `pr`: build 1 commit of series on top of earlier ones. At `docs on` with no doc to change, write reason first: `node <skills>/work-loop/scripts/ledger.js add docs "none: <reason>"`. Then commit with subject from prompt, plain `git commit -m`.

Return `command`, `tests`, `assertion` (failure line from log of step 2, word for word, like `test_parses_empty_file: expected 0 but was 1`), `green` (true when chain ended green), `commands` (each `command`, `lastLine`), `staged` (paths), `reason` (only when `green` false). Made doc change of step 5: also `docs`, 1 entry per file checked, `file` plus `change` or `none` with reason. Scope `pr`: also `commit`, short hash.

## harden

Harden staged change before review. 2 agents, one after other, prompt lists your passes. Attack agent = fresh agent, only `attack`, because agent that wrote code shouldn't test it. Polish agent then does simplify (L only), style, docs in 1 pass, in that order. Each pass works on what earlier passes left. No review agent.

After last pass: closing chain.

Attack agent returns `testsAdded`, `bugsFixed` (each `test`, `fix`), `survived` (each attack code withstood, 1 line), `green`, `reason` (only when `green` false).
Polish agent returns `simplify` when prompt lists it (`cuts`, each `what`, `linesBefore`, `linesAfter`, and `checked`, what you looked at even when nothing could go), `style` (`format` and `lint`, exit code of each, `brief` with `passed` and `total`, `siblings`, files compared), `docs` (1 entry per file checked, `file` plus `change` or `none` with reason, empty only when prompt doesn't list docs pass), `green`, `reason` (only when `green` false).

### attack

Tests that try to break staged change. You didn't write code, don't trust it.

| Angle | Try |
|---|---|
| Boundaries | empty, 1, last index, 1 past it, largest value |
| Malformed input | cut off, wrong encoding, BOM, mixed line endings, duplicate key |
| Concurrency | 2 callers at once, retry of half-finished call, cancel in middle |
| Platform | path separators, case of file names, 32 and 64 bit, locale, time zone |
| Resources | full disk, huge file, missing permission, timeout |
| 2 sources of truth | cache and file, doc and code, schema and parser, count and list |
| Order and state | calls in wrong order, same call twice, state left by failed run |
| UI input | clicks, keys, drags much faster than a person, during layout and animation, press without release |
| UI layout | positions outside window, tiny or huge window, resize or lost focus mid-drag, change of scale or screen |

- Angles 1 by 1, deep where 2 parts of change can really disagree. UI rows only with `UI: yes` in prompt. Angles from plan last.
- No test for argument check type or caller already rules out.
- Test for each rule of spec without one yet.
- Tests fast, same on every run: no sleep to wait, no path of your machine.
- Each attack code withstood goes in `survived`, so record shows attacks that found nothing too.
- New test that fails = bug in code. Fix code, not test.

### simplify

Staged diff: anything that can go.

- Wrapper or helper with 1 caller.
- Option nobody asked for.
- Check for something that can't happen.
- Hand-written code a package, standard file or standard library could replace.

Lines before and after per cut. Make cuts that keep tests green.

### style

Staged diff in line with repo's own style.

1. Formatter and linter with repo's commands.
2. House brief line by line, diff against each line.
3. Each touched part against its sibling: same names, order, layout.

### docs

Prompt has docs knob. Check whether repo wants docs in same commit: agents file, contributing rules, existing changelog. At `docs on` every source change needs doc change or reason. Bring each in line with change:

- changelog. Change to something not released yet edits existing `Unreleased` entry.
- readme, agents file, package metadata.
- references and other docs describing what change touches.
- doc comments of other types or files describing concept change touches.
- each sync item in prompt, 1 entry per item. Target isn't path, like `docs of other types`: open real places, say which ones you checked. `none` reason = fact of this change, like `no option or output changed`, never `not needed`.

## review

Review staged diff, change nothing. No edit, no staging, nothing that writes files or takes long. You get only diff, spec, plan, sync answers, not chat. At scope `pr`: prompt lists commits of branch, each subject counts as commit subject.

Prompt names your lens:

- `correctness`: diff against spec, input that shows each bug. Work through "Correctness" and "Parity and siblings" of [review-checklist.md](review-checklist.md).
- `design`: design and reuse. Work through "Design", "Reuse" and "Shape" of checklist.
- `tests`: tests prove claims, run proves tests. Work through "Claims" and "Verification" of checklist.
- `prose`: every added comment, name, message, doc line, commit subject, by repo-writing and code-comments. Work through "Prose" of checklist.
- `all`: every item of [review-checklist.md](review-checklist.md), then diff against each line of house brief. Also run prose check of chain in "Every stage" (read-only) and each commit subject through its `--text` option. Each hard finding = `prose` finding.

Return `verdict` (1 line) and `findings`, each `severity` (`bug`, `design`, `prose` or `nit`), `location`, `finding`, `trigger` (input or line that shows it).

## fix

Review findings above `nit` 1 by 1, judge each on merits. Every finding ends in `fixed` or `rebutted`, also when 2 are same problem. No finding turned into follow-up. Nits don't come to you: driver shows them in gate.

- Real finding: fix, test first when behavior changes.
- Wrong finding: rebut, 1 line why.
- Closing chain.

Return `fixed` (each `finding`, `change`), `rebutted` (each `finding`, `why`), `green`, `reason` (only when `green` false).
