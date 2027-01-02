# Fixups and reflow

This file covers fixes made before the PR is open and the commit order of a branch before the PR gate. Whether the PR is open is the line: `gh pr view` shows it, CI has run on those hashes and people may have linked them. Each rule here is a default. The user's word overrides it.

## Fixups

- Before the PR is open, a fix to a commit of this branch is a fixup of that commit, never a "fix" commit on top. Once the PR is open, fixes are new commits on top unless the user says otherwise.
- Find the commit with `git blame` on the lines the fix changes. A fix that repairs 2 commits is 2 fixups.
- A test for the finding goes in the same fixup as the code, so the folded commit still has its test and its code together.
- Make the fixup with `git commit --fixup <sha>`. Present it at the commit gate with the commit it folds into. Its subject is the `fixup! <subject>` that git writes.
- Write `fix: fixup of a1b2c3d, <finding>` to the ledger before the fixup is committed. A fixup of source with no doc change gets `docs: none: fixup of a1b2c3d` when the docs of the folded commit still fit, or the doc edit goes into the same fixup. Each sync item that applies needs its own answer again, like `sync: <target>: none: fixup of a1b2c3d` when its state in the folded commit still fits.
- When the branch review finds nothing, there's no fixup round. Write `skip: fixup: no findings` to the ledger.
- You fix a finding of the branch review yourself, test first, and commit it as the fixup. In a run of scope `pr`, the Harden and Fix agents commit their fixups themselves.
- A plain "fix" commit already on the branch that repairs an earlier commit folds the same way. Put it in the reflow table under the commit it repairs.
- Split a function that grew past a screen in its own refactor commit before adding to it.

## Reflow

Before the PR gate, or when the user asks, check whether the order of the commits is easy to follow. Propose a reflow when commits only repair earlier commits of the branch or the order is hard to follow. Never after the PR is open unless the user says so.

The proposal is a table:

| Old commit | New commit | Folds into | New subject |
|---|---|---|---|
| `a1b2c3d` | 1 | | `Add config parser` |
| `e4f5a6b` | | 1 | |
| `c7d8e9f` | 2 | | `Read the config file at start` |

A very large branch may be proposed as several PRs instead, like scaffold, base and feature.

## Gates

- On an unpushed branch, a fold of `fixup!` commits that keeps the order and the subjects doesn't need a gate. The empty diff of step 4 below is the proof.
- A reflow that reorders commits, renames them or folds plain commits shows its table and waits for `Go?`. At `autonomy: auto` it runs and goes in the report.
- On a pushed branch, every rewrite waits for `Go?`, because it needs a force push.

## Fold

Fixups and a reflow run in 1 pass, with 1 backup and 1 check, once before the PR gate. `<base>` is where the branch starts: `git merge-base <default branch> <branch>`.

1. `git branch -f backup/<branch> HEAD`. A backup from an earlier fold only gets replaced once that fold passed its checks.
2. Fixups only, in the same order: `git -c sequence.editor=true rebase -i --autosquash --keep-base <default branch>`. `--keep-base` keeps the branch on its base, so step 4 compares like with like, and the `-c` option keeps the editor closed in every shell. A fixup fold keeps every subject.
3. Otherwise rebuild from `git switch --detach <base>`. For each new commit, in the order of the table:
   - `git cherry-pick -n <commit> <its repairs>`
   - At `docs on`, `node <skills>/work-loop/scripts/ledger.js add docs "none: reflow of <commit>"`, or the docs reason of the old commit.
   - With a sync list and `docs` not `off`, add the `sync` answer of the old commit for each item that applies. The commit guard reads the records of the new HEAD, so write these and the docs reason again before each `git commit` of this step.
   - `git commit -C <commit>` keeps the message, the author and the date.
   - For a new subject, `git commit --amend -m "<new subject>"` keeps the author and the date.

   Then `git branch -f <branch> HEAD` and `git switch <branch>`.
4. `git diff backup/<branch> HEAD` prints nothing. A fold only moves hunks between commits. Any output is a mistake.
5. `git log --format=%s <base>..HEAD` has no `fixup!` line left. Run this check before every push too.
6. `git log --format=raw <range> | grep -c '^gpgsig'` counts the signed commits of a range. When it equals `git rev-list --count <range>` for `<base>..backup/<branch>`, it has to for `<base>..HEAD` too. Don't check with `%G?`, which prints `N` for an SSH signature when no allowed signers file is set.

- Run the fold as normal commands and wait for the user when signing asks for the passphrase, once per commit. Never `--no-gpg-sign`. At `autonomy: auto` with the user away and a passphrase needed, don't fold: leave the fixups, put the fold in the plan file and report it.
- When the rebase stops on a conflict, run `git rebase --abort`. When a cherry-pick stops, run `git reset --hard` on the detached HEAD, then `git switch <branch>`: the branch didn't move. The backup is untouched either way. Show the user the commits that conflict and ask: rebuild in another order, or a commit on top as the exception.
- Write `reflow: <old tip> -> <new tip>, backup backup/<branch>` to the ledger after the fold. Every folded commit and every commit after it has a new hash, so update the hashes in the slice plan in the same step.
- A branch that was pushed before the fold needs `--force-with-lease`.
- Delete the backup ref with the branch after the merge.
