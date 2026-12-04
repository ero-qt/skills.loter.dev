# Stages

The size of a commit picks its stages. Each stage ends with a proof. Write that proof to the ledger as 1 line before you move on. The proof column below shows each record as `<stage>: <proof>`, and `ledger.js` takes the stage and the proof as separate arguments:

```bash
node <skills>/work-loop/scripts/ledger.js add red "test_parses_empty_file: expected 0 but was 1"
```

`ledger.js show` prints the records of the commit in progress. The commit guard reads the `docs`, `skip` and `prose` records. At `docs on` a missing docs reason stops the commit, and only a `docs: none: <reason>` record counts there. [cycle.md](cycle.md) has who runs each stage and how a stopped commit goes on.

## Stages per size

| Stage | trivial | S | M | L |
|---|---|---|---|---|
| Slice plan (once per branch) | | | | yes |
| State check | yes | yes | yes | yes |
| Plan and research | | | agent | agent, in depth |
| Red test | | yes | yes | yes |
| Implement | yes | yes | yes | yes |
| Attack tests | | | yes | yes |
| Docs | driver | driver | agent | agent |
| Review | | 1 agent | 1 agent | 4 agents |
| Fix | | if findings | if findings | if findings |
| Simplify | | | | yes |
| House style | tools only | tools only | tools only | yes |
| Driver verify | yes | yes | yes | yes |
| Gate | yes | yes | yes | yes |
| Record | yes | yes | yes | yes |

trivial and S go by hand, with 1 read-only review agent for S. M and L run the `commit-cycle` workflow. "tools only" means CI's formatter and linter. A stage with nothing to do starts no agent and gets only a `skip: <stage>: <reason>` record: fix without findings above `nit`, docs at `docs off` or at `docs repo` when the plan lists no doc, the fixup round after a clean branch review. At `docs on` the docs agent always runs, because the plan comes before any code. A stage the size calls for that you or the user drop by choice gets the same record. Say in the gate which stage and why.

## What each stage does

| Stage | What happens | Proof for the ledger |
|---|---|---|
| Slice plan | Write the goal as 1 result someone can see ("the tool reads X and prints Y"), the rules for every commit and the commits in order, each with its size and first failing test. Also write down what's out of scope. For a new repo, suggest a readme, changelog, agents file, license and CI once. [slice-plan.md](slice-plan.md) has the form. The user says Go. | `slice: <path>, 5 commits` |
| State check | Run `state.sh`. The tree doesn't have edits you didn't make. | `state: ok, 0 behind` |
| Plan and research | Research the change and plan it before any code exists. [Brief](stage-briefs.md#plan) | `plan: 4 files, 6 tests, 3 sources` |
| Red test | Write the failing tests of the plan and nothing else. [Brief](stage-briefs.md#red) | `red: <the failure line, word for word>` |
| Implement | Write the least code that makes the red tests pass. [Brief](stage-briefs.md#implement) | `green: <the last line of each command>` |
| Attack tests | A fresh agent writes tests that try to break the change and fixes the code when one fails. [Brief](stage-briefs.md#adversarial) | `adv: +9 tests, 2 bugs fixed` |
| Docs | Update the docs the repo wants in the same commit, before the review sees the diff. [Brief](stage-briefs.md#docs) | `docs: changelog +1`, `docs: none: <reason>`, `skip: docs: no doc affected` or `skip: docs: docs off` |
| Review | Read-only agents with no chat context: 1 works through the whole checklist, or 4 split it into correctness, design and reuse, tests and prose. [Brief](stage-briefs.md#review) | `review: 7 findings, 4 above nit`, or `review: inline, 7 findings` without agents |
| Fix | Judge each finding above `nit`. Fix each real finding and rebut each wrong finding. [Brief](stage-briefs.md#fix) | `fix: 3 fixed, 1 rebutted` or `skip: fix: no findings` |
| Simplify | Cut what can go from the diff, with both sizes for each cut. [Brief](stage-briefs.md#simplify) | `simplify: -41 lines` or `simplify: none` with what you checked |
| House style | Run the formatter and the linter, then check the diff against the house brief and each sibling. [Brief](stage-briefs.md#style) | `style: format 0, lint 0, brief 14/14, sibling 3 files` |
| Driver verify | Do this yourself. The staged paths match the plan, nothing foreign is staged, CI's commands pass and the end-to-end run works on the real thing. Read each result from a file with the whole output. | `verify: <the last line of each command>` |
| Gate | Show the commit in the gate shape of SKILL.md, with the nits of the review. At `autonomy: auto`, commit without asking. | `gate: approved` or `gate: auto` |
| Record | Commit and tick the commit in the plan. | `commit: a1b2c3d` |

## State check

`state.sh` fetches and prints the branch, the tree, a missing upstream and how far the branch is behind its base. Then it lists open PRs and issues from everyone that match the words, the user's own PRs and the CI checks of the current branch's PR. Exit code 2 means `gh` is signed out or missing, 3 means the remote isn't on GitHub.

## Research

Look for each of these, in this order, before the plan:

1. Prior art: an older version, the user's own earlier attempts and reference repos, one or two known implementations. When a recognized model exists, follow it instead of reinventing beside it. When the repo already has a precedent for this kind of change, follow it without asking the maintainers first. Before you change behavior that exists elsewhere, read that prior art first. Read the actual code of any reference implementation before describing or planning a mechanism, even in a one-line answer. If what you would write doesn't have a counterpart in the code, ask instead of inventing it.
2. Sibling code: the code the change touches, its tests and its callers, and an existing API, base type or helper before adding one (`rg` for the concept, the repo's own base classes).
3. Packages: a maintained package or an existing tool beats hand-written code. Search the package registry before you wrap a CLI or write a parser.
4. Platform APIs: the standard library, the OS or the runtime may already do it.
5. Docs: the library's docs, then the house style: `CONTRIBUTING*`, `.github/ISSUE_TEMPLATE/`, `.github/PULL_REQUEST_TEMPLATE*`, `.editorconfig`, linter and analyzer config, the CI workflow files (for the exact commands CI runs), `git log --format=%s -30`, recent merged PR titles and bodies. A new project with no precedent follows the language's or the industry's standard. Read the repo's planning or agent docs (`AGENTS.md`, `CLAUDE.md`, decision logs) alongside the code, never instead of it. Notes written down from the user's offhand comments are context, not law. The user's current words win.
6. Open PRs and issues that touch the same code, from the state check.

While you research:

- Measure instead of guessing. One quick test settles a suspected cause faster than reading. Before filing a bug from a symptom, trace the symptom back to its first wrong value. Before claiming something is missing, check whether the code, the disk or the reference already has it.
- Verify every factual claim (what is merged, released, built, what an API does) before stating it.
- When you port code, don't copy it. Read every file of the source first and map what depends on what. Then propose the design. A hack doesn't stay just because the source had it. When dropping it changes behavior, ask first.
- Rebuild outdated build output in full. Don't patch it.

## End of the branch

The slice plan lets the branch review of SKILL.md find what a review of 1 commit can't, like siblings that drifted apart, a type that lost its user or docs that match commit 2 but not commit 5.

## A stretch on auto

`autonomy: auto` skips the commit gate and the yes before the review agents. The review itself still runs. Everything else stays: the commit style, staging by path, the end-to-end check and the CI watch. Never push the default branch.

- The permissions and safety rules of SKILL.md still apply: no downloads, installs, deletes, force pushes or posts in the user's name without a yes.
- A design fork, an unreadable failure or a reserved decision stops only that item. Write it in the plan file for the user and go on with independent work. A public API break counts as a design fork.
- Rebasing your own unpushed commits onto a branch a maintainer updated is fine, since the push stays a fast-forward.
- When signing needs a passphrase and the user is away, commit nothing more and report it.
- Watch CI for up to 30 minutes. Still pending after that: report it as pending.
- End the stretch with one report: what was done and pushed, what waits and why, then one question tool call with every queued decision.
- The stretch is the task or the list the user named with `auto on`, plus the branches that work creates. The work-ethic hook ends it at a resumed session and at the first prompt whose folder is in another repo. The hook can't see work in another repo through `git -C` or absolute paths, a branch you didn't create or a new task. Each of those ends the stretch too: say `auto ended` and gate again.

## Push and after the PR

- At `trailers: off`, `git log --format=%B <base>..HEAD | grep -ci co-authored-by` must print `0` before a push.
- Rebase only the PR the user points at, and only when it conflicts.
- Re-requesting a review through the API often fails on repos the user doesn't own. Give the PR link and the click: Reviewers, the ↻ button next to the reviewer's name.

## Changelog and releases

- A fix to something not released yet changes the existing `Unreleased` entry instead of adding one. Tests, CI and refactors get no entry. Add the entry under `## [Unreleased]` in the file's own form.
- A repo with a changelog but no house form for it follows [Keep a Changelog 2.0.0](https://keepachangelog.com/en/2.0.0/). The types are `Added`, `Changed`, `Deprecated`, `Removed`, `Fixed` and `Security`, in that order. A breaking entry starts with `**Breaking:**`.
- A release bumps the version by [SemVer 2.0.0](https://semver.org/spec/v2.0.0.html): major for a break, minor for a feature, patch for a fix. It turns `## [Unreleased]` into `## [x.y.z] - YYYY-MM-DD`, adds a new empty `Unreleased` above it and updates the compare links at the bottom of the changelog. Tags follow the repo's form.

## Running tests and builds

- Never pipe a test, build or sweep run through `grep`, `head` or `tail`. Redirect the whole run to a log file in the scratchpad, then read the file: `cargo test --offline > "$SP/test-<what>.log" 2>&1; echo "exit $?"`.
- Never start a run while another run of the same project is alive. Never edit or build a project while its run is in flight.
- Never rerun the full suite after a narrow fix that the narrow run already verified. Never retry a long command unchanged. Change something or report.
- Reuse finished artifacts and measurements instead of rebuilding them.
- Make long runs print progress and run headless, with no windows or prompts stealing focus. Give the user a command to watch them.
