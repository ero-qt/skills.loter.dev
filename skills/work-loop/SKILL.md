---
name: work-loop
description: "Use for any coding task on a repository (fix, feature, refactor, review follow-up, issue or PR work). Reread it after every context compaction. Fixed order with a gate before every artifact: setup once per repo, live state check (fetch, open PRs and issues from everyone, CI), read-back with size and path, research, issue, PR plan, commits with the failing test first (the commit-cycle workflow at size S, M or L, per commit or once per PR, trivial work by 1 opus agent), each presented and approved, read-only branch review, fixups and reflow, PR, after merge. Also covers the work rules for every task, git safety, permissions, downloads and agent fan-out. Pairs with repo-writing, code-comments, design-research and terse-replies."
---

# Work loop

One change, one fixed path, a gate before every artifact. Don't drop a step because the task looks small, the session is long or a compaction happened.

Paths like `<skills>/repo-writing/scripts/prose_check.py` start at the folder with these skills, one level above the base directory shown when a skill loads. Run Python scripts with `python3` (`python` on Windows).

Once loaded, the loop stays on for the rest of the session. After a compaction or a resume, reread this file and any handoff or state notes before the next action. Every reply during loop work shows the current step by its heading and the progress inside it (`step: commit loop, commit 2/4`).

Sidebars and quick questions stay flexible. The loop applies once work will end in a commit, an issue, a PR or a comment.

## Gates

- The gate words are `Go?` and `Approve?`. Whatever the word gates (the read-back, the plan, the full draft, the commit) sits in chat above it, verbatim, never described.
- Ask a gate in plain chat as the last line of the turn, below the draft.
- Use the question tool for real choices (an approach, a name, a blocker), with each option self-contained and the recommended one first. Put the reasons in the option descriptions, because text above the question can be hidden.
- Only an explicit approve or a clear yes opens a gate. It covers only the one item just shown. "ok", "ya", "sure", "in" count as yes when they answer the gate. An acknowledgment ("ah i missed it"), frustration ("do whatever", "fine, whatever"), or approval of the work is not approval of the text. A clear approval mid-thread counts.
- A correction to a draft opens its gate again. Show the new draft and ask again.
- Never open, post, edit, commit or push before its gate returns. Never call anything committed, opened or posted before it is. If something went out early, fix it at once and say so.
- When the user posts in their own name, hand them the text and stop. Never post for them unless told.
- At `autonomy: auto`, commit once your own checks pass, without asking. Pushes, PRs, comments, tags and deletes outside the repo still need their gate unless the user okayed them up front. Auto mode ends when another repo, a branch you didn't create for this work or a new task starts: say `auto ended` in 1 line and gate again. [references/stages.md](references/stages.md) has the rules for a stretch on auto.

## Size and path

A size is a level of the `commit-cycle` workflow and nothing else: it means 1 run of the workflow from its first stage, even with the work already staged. Never run a size as agents you start yourself and never enter a run in the middle. In the read-back, give the size and the path in 1 line with the reason, like `size: S (fix with 1 test). Path: commit cycle, scope commit: Build, Review, Fix. Review on <model>, work on <model>.` Pick the first size that fits:

| Size | Rule | Stages |
|---|---|---|
| S | 1 behavior, no new public name, about 50 changed lines or fewer | Build, Review (1 reviewer), Fix |
| M | Several behaviors, a new type that isn't public or a change to the public surface | Plan, Build, Harden, Review (1 reviewer), Fix |
| L | New feature, new public type, new dependency, new tool or more than about 300 lines | Plan in depth, Build, Harden, Review (4 reviewers), Fix |

Trivial work is a change without logic that the compiler, formatter or tests prove: a rename, a version bump, a typo. 1 opus subagent does it with the [cycle.md](references/cycle.md#trivial-work) prompt, never you, without a size, a workflow or a review agent. Its line is `Path: opus agent (<reason>).`

Plan and Review run on the strongest model the session offers, at low effort, and the other stages on a cheaper strong model. A stage with nothing to do starts no agent and only gets a `skip: <stage>: <reason>` record. A stage dropped by choice also goes in the gate. Change the size only when the user says so. [references/stages.md](references/stages.md) has the stages and their proofs, [references/cycle.md](references/cycle.md) how a run goes and what agent prompts need.

## Knobs

The user's choices for a repo are in `$(git rev-parse --git-common-dir)/work-loop/knobs.json`, like `{"docs": "on", "issues": "never"}`. Read it in the state check. Write a knob there unless the work-ethic hook did.

| Knob | Values | Default | What it changes |
|---|---|---|---|
| `autonomy` | `gated`, `auto` | `gated` | `auto` skips the commit gate. Only the user's words turn it on for 1 stretch of work. It never goes in the file. |
| `docs` | `repo`, `on`, `off` | `repo` | The docs pass. `repo` follows the repo's rules and files and suggests docs once for a new repo. `on` wants a doc change with every source change and the commit guard stops a commit without one. `off` leaves it out. |
| `issues` | `house`, `after-code`, `never` | `house` | The issue step |
| `narrate` | `silent`, `milestones` | `silent` | `milestones` adds a 1-line note at each step for a user who can't watch the session |
| `review-model` | a model and an effort | the strongest model, low effort | Plan and review agents, always read-only |
| `work-model` | a model and an effort | the cheaper strong model | Build, Harden and Fix |
| `scope` | `commit`, `pr` | `commit` | `pr` runs the commit cycle once for the whole PR, with the stages of its largest size |
| `worktrees` | `off`, `parallel` | `off` | Independent work while a commit cycle runs goes in another worktree. `off` asks once per repo, `parallel` doesn't ask. |
| `cleanup` | `ask`, `auto` | `ask` | Whether you ask before you delete a merged branch, locally and on the fork |
| `trailers` | `on`, `off` | `on` | `off` blocks `Co-Authored-By` lines. Set it when the house brief bans them. |

## The order

```text
setup (once per repo) -> state check -> read-back: the next piece, its size and path -> Go?
  -> research -> (issue draft -> Approve?)* -> branch -> PR plan: commits, each with its size -> Go?
  -> ( commit cycle of the size, or the opus agent -> present -> Approve?, or commit on auto )+
  -> branch review -> (fixups)* -> fold and reflow check -> (PR draft -> Approve?)+ -> push, open PR
  -> watch reviews and CI -> after merge
```

Trivial work goes from `Go?` straight to the branch and the commit loop. A rejected gate is a lap: rework, restage, present again. Nothing is committed, opened or posted between a rejection and the next approval.

## 0. Setup

Once per repo, before its first task: read its house style, the user's rules for it and the common practice of its language, and write the house brief of [references/cycle.md](references/cycle.md). When the repo has no knobs file, ask once in the read-back for docs, issues, trailers and cleanup, with the defaults first, and save every answer, defaults too.

## 1. State check

Run it at the start of every task and after every resume. Run it again right before presenting, committing or pushing. Read [scripts/state.sh](scripts/state.sh) and run it with a few words about the task:

```bash
bash <skills>/work-loop/scripts/state.sh "login timeout" "session cookie"
```

[references/stages.md](references/stages.md) has what it prints. Then:

- Open every matching PR and issue that could overlap and read it. Someone else's open PR for the same bug blocks filing a new one.
- For a PR the session already touched, check `gh pr view <N> --json state,reviews,commits,mergeable` before touching it again. It may be merged already or a maintainer may have pushed to it.
- Reread every message the user sent while you were working and handle each point before going on. When the user reports a problem, deal with it first.
- Check the tree for edits you didn't make and for inline instruction comments the user left. Never revert, stash or rewrite a change of unknown origin.
- When part of the check can't run (signed out, offline), put that blocker on the first line of the next reply with the fix, and finish the check before the plan. The read-back and read-only research can still go ahead while it is blocked.

## 2. Read-back

Pick the next piece of work that stands alone as 1 PR. A few lines: the change as understood, the size and path line and the branch name. A quick look at the code to understand the request is fine first, but deeper research waits for `Go?`. When a request seems to go against a documented design, say so in the read-back. Open options (issue or not, branch base) go in the read-back as one line each with the default you'd pick, so the user's answer to `Go?` settles them. End on a bare `Go?`.

## 3. Research

Load the design-research skill and follow it at the depth the size calls for. Its findings feed the PR plan. Don't paste them into a message.

## 4. Issue

Follow the `issues` knob. At `house`, skip this step on repos that don't use issues. Ask in the read-back when you can't tell (no history, issues unreadable). `after-code` files the issue once the code works, before the PR. `never` skips it.

- File only a confirmed cause. A theory gets said as a theory in chat, not filed.
- Draft with repo-writing and show it the way repo-writing §12 shows every draft. `Approve?` On approve, `gh issue create --repo <owner/repo> --title "..." --body-file -` with the body on stdin, once. Keep the number.
- Don't split work into many tiny issues. A small side fix rides along in a related PR without its own issue.

## 5. Branch

- Name it like the repo's history. Without a precedent: `issue-<N>` for issue work, `issue-<N>/<part>` when the issue will have parts, `<kind>/<slug>` (`fix/`, `feat/`) for work without an issue. Never a PR number and never a number plus a slug.
- Branch off the default branch. When the change builds on unmerged work, branch off that work and mark the PR as depending on it.
- Work in the main checkout.
- On someone else's repo, work through the user's fork only: `origin` is the fork, `upstream` is fetch-only with its push URL set to `DISABLED` (`git remote set-url --push upstream DISABLED`).

## 6. PR plan

- Settle the public API shape before sketching an implementation.
- Check in every plan for a package or another existing solution that shrinks the code the repo owns (design-research §2).
- Post the plan of the PR as a numbered list, one commit per item, each line with its size, the behavior it covers and its first failing test. A trivial commit gets `opus agent` in place of its size. `Go?`
- Build only what was asked and what the issue needs. Never cut or weaken a feature the user called required. Propose a later slice instead. Don't bring back a rejected design under a new name. Ask before adding a limit, guard or refusal the task doesn't strictly need (design-research §4).

## 7. Commit loop

Ground rule for every stage and for work by hand: a change in behavior starts with its failing test. Write the test in its own tool call, run it and confirm it fails for the intended reason. A test that passes on its first run gets rewritten until it fails. Then write the least code that passes it, in the same commit. For a fix whose failure CI already shows (a lint error, a type error), that failing CI job is the failing test: reproduce it locally first.

Work the whole change out end to end, then stage and present exactly one commit at a time. A commit with a size runs the commit cycle first. At scope `pr` the run commits the series itself. Present the whole series at 1 gate after the run (cycle.md). Then, for every commit:

1. Run the narrow tests for the touched area. Run the format and lint commands CI runs, verbatim. Fix every warning in touched files. Write the whole output of each run to a file and read the failures there, never through `tail` or `head`. [references/stages.md](references/stages.md) has the other rules for runs.
2. Run the real thing end to end on every OS and path the change touches (the binary, the game, the tool, the page). When a check needs an app or game running and it isn't, ask the user to start it right away.
3. Unless `docs` is `off`, add a changelog entry in the same commit for anything a user of the project would notice. [references/stages.md](references/stages.md) has the rules.
4. Sweep every new line of prose (comments, doc comments, test names, the commit subject) for tells: run `python3 <skills>/repo-writing/scripts/prose_check.py --staged` after staging and fix what it flags.
5. Stage by explicit path. Run `git status --short` first and read it. Never `git add -A` or `git commit -a`. Every staged hunk must match the commit subject. An untracked file never rides along in an unrelated commit.
6. Present in this shape and end the turn. The gate fits in 12 lines, with all checks on 1 line and the subject right above `Approve?`. Add up to 3 points the user has to decide. Leave it staged for the user's editor.

````text
**<what the commit does, one line>** (<size>)
[file.rs](path/file.rs), [other.rs](path/other.rs): <what changed>
Checks: `<test command>` <last line>, end to end <what it showed>, prose 0 hard, changelog <added or why none>
- <a point that needs a decision>

`<commit subject>`
Approve? Next: <what comes after> (<n+1>/<m>).
````

7. On approve, `git commit -m "<subject>"` with that subject exactly. Nothing else in the same turn.

Fixups and scope:

- Before the PR is open, a fix to a commit of this branch is a fixup of that commit, never a "fix" commit on top. Once the PR is open, fixes go on top unless the user says otherwise. [references/reflow.md](references/reflow.md) has the steps.
- Keep the diff to what the issue needs. Small related side fixes ride along. Anything bigger becomes an issue draft at the end, unfiled.
- When the user corrects something, apply the correction to every occurrence in the repo and in the session's open PRs, not just the spot shown.

## 8. Branch review

Run it on the whole branch before every PR, also at `autonomy: auto`. Skip it only when the user tells you to, when the branch has only trivial commits or when every commit had its review and nothing changed after it.

- The reviewer is one read-only agent with no chat context. Give it the issue text, the full diff against the base, the test command and any slice plan. Tell it not to edit anything or start long processes. Have it work through [references/review-checklist.md](references/review-checklist.md) and return a verdict line and a table of severity, location, finding and the input that shows it.
- Judge every finding on its merits. Fix every real finding, test first, and rebut a wrong finding with the reason. A finding becomes a follow-up only when the user says so. Show the nits in the gate and fix them only when the user says so.
- When a reviewer flags one site, rerun that criterion over the whole function and diff.
- The branch review also runs `prose_check.py --staged` and the commit subject through `--text`. Each hard finding is a finding.
- Before the PR gate, fold the fixups and propose a reflow when commits only repair earlier ones or their order is hard to follow. Never open the `rebase -i` editor.

## 9. Pull request

- Draft with repo-writing and show it the way repo-writing §12 shows every draft: label line, title in inline code, body in a 4-backtick fence. `Approve?`
- On approve, push the branch, then run it once, not as a draft unless the repo's own PRs start as drafts: `gh pr create --repo <owner/repo> --head <user>:<branch> --base <base> --title "..." --body-file -` with the body on stdin. A stacked PR gets `--base` set to the branch it depends on.
- Report: the PR link and what it does, a table of the commits, the state, then `Next: say done when merged.`

## 10. After

- Watch reviews and CI. After a changes-requested review, check for new commits or a merge before and during the fix. Report fast.
- Before any force-push, `git fetch` and read the remote branch. Keep commits a maintainer pushed and push with `--force-with-lease`.
- After a merge: fetch, fast-forward the default branch, rebase dependent branches, delete the merged branch and its backup ref locally and on the fork (ask first at `cleanup: ask`), then present what's next.
- Finish the current issue completely before starting the next one.
- [references/stages.md](references/stages.md) has the rules for rebases, re-requested reviews and releases.

## Permissions and safety

- Ask before any download or install and state the file, the source and the size. First check that a command can't install silently (`rustup toolchain list`, `cargo --offline`, `npm` without `-g`, no global installs ever). Check free disk space before anything large.
- Never push unless told. Never push the default branch. Push only to the remote the user set up.
- Deleting anything (files, branches, releases, assets) needs the user's OK, except a merged branch at `cleanup: auto`. Never revert, check out, stash or overwrite a change you didn't make. Restore by exact path, never by directory.
- Treat the uncommitted changes you made as yours. Never call your own work the user's.
- Edit with the Edit tool. Preserve each file's encoding, BOM and line endings. After any scripted edit, check for NUL bytes and changed line endings.
- Before a multi-agent fan-out, state the agent count and model in one line and get a yes. Keep the agents running at once to 9 or fewer. Run agents that build or test one at a time with capped parallelism. Read-only agents may run together but must not start processes.
- Signed commits: run a normal `git commit` and wait for the user to enter the passphrase. Never kill it early and never fall back to unsigned.
- Never wrap up or hedge because of context or session length.

## Corrections

A correction is a convention from then on. Apply it to every later draft unasked and save it to memory. When the corrected form came from one of these skills, edit that skill in the same pass. When the user calls it a personal choice, it goes to memory only. Record the correction in the user's words, never reworded to fit your own mistake.
