# Stages

The size of a commit picks its stages. Each stage ends with a proof. Write that proof to the ledger as 1 line before you move on. The proof column below shows each record as `<stage>: <proof>`, and `ledger.js` takes the stage and the proof as separate arguments:

```bash
node <skills>/work-loop/scripts/ledger.js add build "fails: test_parses_empty_file: expected 0 but was 1; passes: OK"
```

`ledger.js show` prints the records of the commit in progress. The commit guard reads the `docs`, `prose` and `sync` records. In a repo with a `.git/work-loop/sync` list, each item that applies needs a staged change or a `sync: <target>: <answer>` record, like `sync: readme.md: none: internal rename`. Without that list, a missing docs reason stops the commit at `docs on`, and only a `docs: none: <reason>` record counts there. [cycle.md](cycle.md) has who runs each stage and how a stopped commit goes on.

## Stages per size

| Stage | trivial work | commit-s | commit-m | commit-l | pr-m | pr-l |
|---|---|---|---|---|---|---|
| Slice plan (once per branch) | | | | yes | | yes |
| State check | yes | yes | yes | yes | yes | yes |
| Plan and research | | | | agent, in depth | agent | agent, in depth |
| Build | opus agent | agent, also the docs | agent | agent | agent per commit, also the docs | agent per commit, also the docs |
| Harden | | | attack, style, docs | attack, simplify, style, docs | attack, style, docs | attack, simplify, style, docs |
| Review | | 1 agent | 1 agent | 4 agents | 1 agent | 4 agents |
| Fix | | if findings | if findings | if findings | if findings | if findings |
| Driver verify | yes | yes | yes | yes | yes | yes |
| Gate | yes | yes | yes | yes | yes | yes |
| Record | yes | yes | yes | yes | yes | yes |

SKILL.md picks the workflow by the size of the commit, or by the largest commit of the PR at scope `pr` ([cycle.md](cycle.md#scope)). Trivial work doesn't have a size or a workflow: 1 opus agent makes the change and the doc change and ends with the closing chain ([cycle.md](cycle.md#trivial-work)). At `autonomy: auto`, you review its diff yourself and write the `review` record. `commit-s` doesn't have a Harden stage, so its Build agent also makes the doc change. In a pr workflow each Build agent makes the doc change of its own commit. Docs is the last pass of Harden. It runs unless the knob is `docs off`, because the code exists by then and the plan only listed the docs it expected to change. A stage with nothing to do starts no agent and gets only a `skip: <stage>: <reason>` record: fix without findings above `nit`, the fixup round after a clean branch review. A stage that you or the user drop by choice has a smaller workflow only when that workflow is the size minus the stage: M without Harden runs `commit-s`. For every other drop, like Review at any size, Plan or Harden from L, or any stage of a pr run, do that commit by hand under the ground rule of SKILL.md §7, with the branch review of §8 as its review, and say so in the gate. Either way, write the skip record for the dropped stage yourself and say in the gate which stage and why.

## What each stage does

| Stage | What happens | Proof for the ledger |
|---|---|---|
| Slice plan | Write the goal as 1 result someone can see ("the tool reads X and prints Y"), the rules for every commit and the commits in order, each with its size and first failing test. Also write down what's out of scope. [slice-plan.md](slice-plan.md) has the form. The user says Go. | `slice: <path>, 5 commits` |
| State check | Run `state.sh`. The tree doesn't have edits you didn't make. | `state: ok, 0 behind` |
| Plan and research | Research the change and plan it before any code exists. [Brief](stage-briefs.md#plan) | `plan: 4 files, 6 tests, 3 sources` |
| Build | Write the failing tests of the plan first, then the least code that makes them pass. [Brief](stage-briefs.md#build) | `build: fails: <the failure line, word for word>; passes: <the last line of each command>`, in `commit-s` also the `docs` and `sync` records of the Harden row |
| Harden | A fresh agent writes tests that try to break the change. Then a 2nd agent makes the cuts for L, the house style and the docs in 1 pass. [Brief](stage-briefs.md#harden) | `harden: +9 tests, 2 bugs fixed, 6 attacks survived; -41 lines, 3 cuts; format 0, lint 0, brief 14/14, sibling 3 files`, plus `docs: changelog +1` or `docs: none: <reason>` from the docs pass and 1 `sync: <target>: <answer>` per sync item, which the agents write themselves at scope `pr` |
| Review | Read-only agents with no chat context: 1 works through the whole checklist, or 4 split it into correctness, design and reuse, tests and prose. [Brief](stage-briefs.md#review) | `review: 7 findings, 4 above nit` |
| Fix | Judge each finding above `nit`. Fix each real finding and rebut each wrong finding. [Brief](stage-briefs.md#fix) | `fix: 3 fixed, 1 rebutted` or `skip: fix: no findings` |
| Driver verify | Do this yourself. The staged paths match the plan, nothing foreign is staged, CI's commands pass and the end-to-end run works on the real thing. Check the `sync` answers against the final staged diff again, because Fix runs after them. After the last stage, run each command that Build or the trivial work agent reported as `not run` yourself in the background. Wait for its result, then go to the gate. Read each result from a file with the whole output. | `verify: <the last line of each command>` |
| Gate | Show the commit in the gate shape of SKILL.md, with the nits of the review. At `autonomy: auto`, commit without asking. | `gate: approved` or `gate: auto` |
| Record | Commit and tick the commit in the plan. | `commit: a1b2c3d` |

## State check

`state.sh` fetches and prints the branch, the tree, a missing upstream and how far the branch is behind its base. It also lists every other local branch that isn't merged into the base and is behind it. A squash-merged branch is in that list too. Delete a branch whose work is already merged, as the `cleanup` knob says, and rebase the others by the rules under [Push and after the PR](#push-and-after-the-pr). Then it lists open PRs and issues from everyone that match the words, the user's own PRs and the CI checks of the current branch's PR. Exit code 2 means `gh` is signed out or missing, 3 means the remote isn't on GitHub.

## Research

The list of places to look, the depth for each size and the design defaults are in `<skills>/design-research/SKILL.md`.

## End of the branch

The slice plan lets the branch review of SKILL.md find what a review of 1 commit can't, like siblings that drifted apart, a type that lost its user or docs that match commit 2 but not commit 5.

## A stretch on auto

SKILL.md lists what `autonomy: auto` skips, under Gates and under Permissions. The review itself still runs. The other work rules stay: the commit style, staging by path, the end-to-end check and the CI watch. Never push the default branch.

- The permissions and safety rules of SKILL.md still apply: no downloads, installs, deletes, force pushes or posts in the user's name without a yes.
- A design fork, an unreadable failure or a reserved decision stops only that item. Write it in the plan file for the user and go on with independent work. A public API break counts as a design fork.
- Rebasing your own unpushed commits onto a branch a maintainer updated is fine, since the push stays a fast-forward.
- When signing needs a passphrase and the user is away, commit nothing more and report it.
- Follow CI for up to 30 minutes with the steps under [Push and after the PR](#push-and-after-the-pr). Also schedule 1 check-in at 30 minutes, in case no event comes. When only the user can make the subscription work, queue that question for the report and rely on the check-in. A watch, when there is no way to subscribe at all, replaces the check-in and gets a timeout of 30 minutes. Report what is still pending then as pending.
- End the stretch with one report: the PR plan, what was done and pushed, what waits and why, then one question tool call with every queued decision.
- The stretch is the task or the list the user named with `auto on`, plus the branches that work creates. A hook ends it at a resumed session and at the first prompt whose folder is in another repo. The hook can't see work in another repo through `git -C` or absolute paths, a branch you didn't create or a new task. Each of those ends the stretch too: say `auto ended` and gate again.

## Push and after the PR

- At `trailers: off`, `git log --format=%B <base>..HEAD | grep -ci co-authored-by` must print `0` before a push.
- Right after opening a PR, subscribe to its activity as a step of its own with a tool like `subscribe_pr_activity`. Load the tool first when it isn't loaded yet. CI results, reviews and the merge then wake the session. When subscribing needs a step you can do, like connecting the repo to the session with a tool like `add_repo`, do that first. When it needs the user, like a new sign-in to the server of the tool, ask and don't watch meanwhile. Only when there is no way at all, start 1 `gh pr checks <N> --watch` in the background or schedule 1 check-in for the time CI should be done. Never poll a PR in a loop. Unsubscribe after the merge.
- After every merge in a repo the user owns, rebase their other open branches onto the updated default branch, also when nothing conflicts. Bring it up yourself. Rebase unpushed branches right away. Pushed ones need a force push, so ask 1 `Go?` for all of them before you rebase. At `autonomy: auto`, queue the whole rebase of the pushed ones for the report.
- In someone else's repo, like for a PR from a fork, rebase only the PR the user points at or one that conflicts. A force push there reruns CI and can dismiss approvals.
- Don't rewrite someone else's branch or commits a maintainer pushed unless the user asks.
- Rebase locally with `git rebase <default branch>`, so every commit gets signed again. A branch stacked on the merged one takes `git rebase --onto <default branch> <old tip of the merged branch>`, because a squash or rebase merge gave those commits new hashes. Count the signed commits before and after (step 6 of [reflow.md](reflow.md#fold)). Then push with `--force-with-lease` as its own command, only when none is missing.
- In a repo with signed commits, never rebase through GitHub, neither to update a branch nor to merge it, because GitHub drops the signatures. A squash merge drops them too, so say that when the user picks one.
- Re-requesting a review through the API often fails on repos the user doesn't own. Give the PR link and the click: Reviewers, the ↻ button next to the reviewer's name.

## Changelog and releases

- A fix to something not released yet changes the existing `Unreleased` entry instead of adding one. Tests, CI and refactors get no entry. Add the entry under `## [Unreleased]` in the file's own form.
- A repo with a changelog but no house form for it follows [Keep a Changelog 2.0.0](https://keepachangelog.com/en/2.0.0/). The types are `Added`, `Changed`, `Deprecated`, `Removed`, `Fixed` and `Security`, in that order. A breaking entry starts with `**Breaking:**`.
- A release bumps the version by [SemVer 2.0.0](https://semver.org/spec/v2.0.0.html): major for a break, minor for a feature, patch for a fix. It turns `## [Unreleased]` into `## [x.y.z] - YYYY-MM-DD`, adds a new empty `Unreleased` above it and updates the compare links at the bottom of the changelog. Tags follow the repo's form.

## Running tests and builds

- The log file of a run goes in the scratchpad. It takes the place of a pipe through `grep` too: `cargo test --offline > "$SP/test-<what>.log" 2>&1; echo "exit $?"`.
- The foreground limit is 10 minutes in Claude Code. Set a timeout that fits the run. Start a longer run in the background, then go on with other work or end the turn, because its end wakes the session. The only `sleep` that's fine is a short pause, 30 seconds at most, before you check a server that just started. To wait for something that isn't a command of yours, run a loop in the background that checks for it.
- Never edit or build a project while its run is in flight.
- Never rerun the full suite after a narrow fix that the narrow run already verified. Never retry a long command unchanged. Change something or report.
- Reuse finished artifacts and measurements instead of rebuilding them.
- Rebuild outdated build output in full. Don't patch it.
- Make long runs print progress and run headless, with no windows or prompts stealing focus. Give the user a command to watch them.
