---
name: work-ethic
description: "Use when the user changes or asks about a knob (auto mode, docs, issues, progress notes, agent models, worktrees, branch cleanup, commit trailers, sign-offs, dashes, curly quotes, spelling, run-time verbs in commit subjects or the terse level), asks which knobs are in effect or how often the rules got broken, asks which of repo-writing, code-comments, terse-replies, design-research and work-loop covers what, or right after a compaction to reload the skills in order. Not for the work itself, which the other 5 skills cover."
---

# Work ethic

This skill ties together repo-writing, code-comments, terse-replies, design-research and work-loop. It keeps the knobs and counts how often a rule gets broken.

Paths like `<skills>/work-loop/...` start at the folder above this skill's base directory.

## Which skill does what

| Work | Skill |
|---|---|
| Chat replies | terse-replies |
| Commits, PRs, issues, review replies, readmes, changelogs, error messages and UI text | repo-writing |
| Code, names, comments, log lines, tests | code-comments |
| Research before a plan and design decisions, like asking before adding a limit | design-research |
| The order of a repo task, its gates and its commits | work-loop |
| Rules for every task, like git safety and permissions | work-loop |

Most tasks need more than 1. A commit follows work-loop for the steps, code-comments for the code and repo-writing for the subject. The reply that shows it follows terse-replies.

## Work rules

The work rules for every task, like git safety and permissions, are in work-loop. The design rules, like asking before adding a limit, are in design-research.

## After a compaction

Load the skills again in this order: terse-replies, repo-writing, code-comments, work-loop. Then read `<skills>/work-loop/references/cycle.md` and, if the repo has one, the house brief `.git/work-loop/house.md`. Read the newest ledger record with `node <skills>/work-loop/scripts/ledger.js last`. Do this before the next action and before you ask the user anything these files answer.

## Subagents

A subagent starts without the skills or the chat. When it writes code or repo text, put the path of the house brief in its prompt and tell it that repo text follows `<skills>/repo-writing/references/tells.md`. The work-loop stage agents already load repo-writing and code-comments. The plan agent also loads design-research.

## Hooks

The plugin's hooks run for the whole session, whether this skill is loaded or not.

- At every prompt, `scripts/knobs.js` saves the knob phrases. When the prompt changed a knob, it shows the knobs in 1 line, like `knobs: terse full, gated`. After a reply that broke a terse rule, it shows the broken rule once. Any other prompt gets no text, so the hook doesn't cost tokens.
- At the start of a session it shows the terse rules and the knobs. After a compaction it also lists the skills to load again and the path of work-loop's `cycle.md`. After a compaction, a resume or a fork it gives the house brief and the newest ledger record. In a repo without a house brief, every session start points at the setup in `cycle.md`, and that line takes the place of the house brief line. It also exports the plugin's data folder as `LOTER_DATA`.
- At the end of each turn, `reply-check.js` of terse-replies writes down the reply rules it finds broken. It never stops the turn.
- Before a `git commit`, `commit-guard.js` of work-loop stops a commit with a `Co-Authored-By` or generated-with line at `trailers off`, a `Signed-off-by` line or `git commit -s` at `signoff off`, a hard prose finding or a path that must never be staged. When the repo has a list in `.git/work-loop/sync`, it also stops a commit while an item that applies has no staged change and no reason in the ledger, unless `docs` is `off`. Without that list, source that changed without a doc change stops the commit at `docs on` and warns at `docs repo`. At `runtime-subjects off` it also warns about a run-time verb at the start of the subject.
- Before a command with a `sleep`, `command-guard.js` of work-loop stops one that only waits: a command that does nothing but sleep, a loop with a sleep in the foreground or more than 30 seconds of sleep. A loop in the background passes.
- Before a `gh pr merge --rebase` or `gh pr update-branch --rebase`, `command-guard.js` stops the command in a repo with signed commits, because GitHub drops the signatures.
- Before a `git push` in a repo with signed commits, `command-guard.js` stops the push when a commit by the user in it doesn't have a signature or when a rebase comes before it in the same command.
- After a `gh pr create` that opened a PR, `command-guard.js` adds a note to subscribe to that PR. It never stops anything and doesn't count as a slip.

## Knobs

The user changes a knob by saying its phrase on a line of its own, like `docs on`. The terse phrases also work inside a sentence. `auto on` only works as the whole message, because a subagent report also comes in as a prompt.

| Knob | Phrase | Skill |
|---|---|---|
| `terse` | `terse lite`, `terse full`, `terse ultra`, `normal replies` | terse-replies |
| `autonomy` | `auto on`, `auto off` | work-loop |
| `docs` | `docs repo`, `docs on`, `docs off` | work-loop |
| `issues` | `issues house`, `issues after-code`, `issues never` | work-loop |
| `narrate` | `narrate silent`, `narrate milestones` | work-loop |
| `review-model`, `work-model` | `review-model <model> [effort]` | work-loop |
| `scope` | `scope commit`, `scope pr` | work-loop |
| `worktrees` | `worktrees off`, `worktrees parallel` | work-loop |
| `cleanup` | `cleanup ask`, `cleanup auto` | work-loop |
| `trailers` | `trailers on`, `trailers off` | work-loop |
| `signoff` | `signoff on`, `signoff off` | work-loop |
| `dashes` | `dashes on`, `dashes off` | repo-writing |
| `curly-quotes` | `curly-quotes on`, `curly-quotes off` | repo-writing |
| `spelling` | `spelling american`, `spelling british` | repo-writing |
| `runtime-subjects` | `runtime-subjects on`, `runtime-subjects off` | repo-writing |

The Knobs section of work-loop and the Levels table of terse-replies give the default and what each value does, apart from the last 6 knobs. Those don't have a default. The commit guard and the prose check ignore them, and they stay out of the knob line, until a value is saved, by the user's pick or by the setup of work-loop:

- `trailers off` stops commits with a `Co-Authored-By` or generated-with line.
- `signoff off` stops commits with a `Signed-off-by` line and `git commit -s`.
- `dashes off` stops commits with an em dash, an en dash or ` -- ` as a dash.
- `curly-quotes off` stops commits with curly quotes.
- `spelling american` makes the prose check flag British forms, which doesn't stop a commit. `spelling british` turns that rule off.
- `runtime-subjects off` warns about a commit subject that starts with a verb for what the code does at run time, like `make` or `allow`. It never stops a commit.

`on` allows what `off` stops or warns about. The prose check of repo-writing flags trailers, sign-offs, dashes and curly quotes in drafts too.

Where each knob is saved:

- `terse` goes in `${CLAUDE_PLUGIN_DATA}/knobs.json`, the user's file, so it stays the same in every repo and session. Scripts run from Bash find that folder through `LOTER_DATA`.
- `autonomy` lasts for 1 stretch of work and never goes in a file. A resumed session, another repo or a new task starts gated again.
- The rest go in `.git/work-loop/knobs.json` of the repo, which wins over the user's file. Outside a repo they go in the user's file.

When the user asks for a knob in other words, or wants a default for every repo, save it yourself:

```bash
node "${CLAUDE_SKILL_DIR}/scripts/knobs.js" --data "${CLAUDE_PLUGIN_DATA}" set docs on
node "${CLAUDE_SKILL_DIR}/scripts/knobs.js" --data "${CLAUDE_PLUGIN_DATA}" set review-model <model> low --user
node "${CLAUDE_SKILL_DIR}/scripts/knobs.js" --data "${CLAUDE_PLUGIN_DATA}" --session "${CLAUDE_SESSION_ID}" show
```

`set` refuses `autonomy`, because only the user's own words turn auto mode on. When the user asks for auto mode in other words, ask them to send `auto on` as a message of its own.

## Slips

The hooks write every rule they find broken to `${CLAUDE_PLUGIN_DATA}/slips.jsonl`. When the user asks how often the rules get broken, run this and show its lines as they are:

```bash
node "${CLAUDE_SKILL_DIR}/scripts/status.js" --data "${CLAUDE_PLUGIN_DATA}" --days 7
```
