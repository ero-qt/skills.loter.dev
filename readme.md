# Skills

Skills for Claude Code that make it work on a repository like a careful contributor and write like a person.

## Install

```text
/plugin marketplace add ero-qt/skills.loter.dev
/plugin install repo-writing@skills.loter.dev
/plugin install code-comments@skills.loter.dev
/plugin install terse-replies@skills.loter.dev
/plugin install design-research@skills.loter.dev
/plugin install work-loop@skills.loter.dev
/plugin install work-ethic@skills.loter.dev
```

`repo-writing` needs [Vale](https://vale.sh) for its full check.

```text
winget install errata-ai.Vale
```

If your `~/.claude/settings.json` has its own per-prompt reminder for these skills, remove it. The work-ethic hooks replace it.

Each skill is its own plugin, so you can pick the ones you want. `work-loop` also installs `design-research`. `work-ethic` needs the other 5 and installs them with it.

## Skills

- [`repo-writing`](skills/repo-writing/SKILL.md): Writes commit messages, PR and issue text, review replies, docs and the messages a program shows its users. It reads the repo's templates and history first, then writes in plain words with the usual AI phrasings swept out. A prose check script flags the leftovers.
- [`code-comments`](skills/code-comments/SKILL.md): Makes code explain itself through names, types, blank lines and small functions. A comment stays only for what the code can't show and reads as what the code does, then why.
- [`terse-replies`](skills/terse-replies/SKILL.md): Keeps chat replies caveman-short at 3 levels (lite, full, ultra) with the same AI tells banned as in repo-writing. The answer or the blocker comes first. Steps come with exact commands and clicks, every reply ends on the state and the next step, and decisions go through the question tool. A check from work-ethic logs the replies that break these rules at the end of each turn.
- [`design-research`](skills/design-research/SKILL.md): Does the research before a change gets planned. It goes through the same list of places for every task, from the user's rules and prior art to packages, the platform's own APIs and the docs. Then it settles the design: the platform's default behavior first, no limit or check on input that the change doesn't strictly need, 1 shared definition for a value that several parts need and the simpler ways listed before an unusual construct. A bigger change gets a findings file that the PR plan is built from.
- [`work-loop`](skills/work-loop/SKILL.md): Runs every repo task in one fixed order. It checks open PRs, issues and CI first, plans the commits, writes a failing test before the code, runs the real thing end to end, gets a read-only review and only then opens the PR. The size of each commit picks the workflow that runs its stages. Choices like filing issues or the review model are knobs with defaults. A state script does the first check, 1 workflow per size runs the steps of a commit, or of a whole PR, through agents and a ledger script writes down the proof of each step. A hook from work-ethic stops commits with a sign-off or a generated-with line, a dash or a file that must never be staged.
- [`work-ethic`](skills/work-ethic/SKILL.md): Ties the other 5 skills together. It lists which skill covers what and what to load again after a compaction. It keeps the knobs, like the docs pass or the terse level. You change a knob by saying its phrase, like `docs on`. A hook shows all knobs in 1 line at the start of a session and after you change a knob. Its plugin also runs the hooks of terse-replies and work-loop. A status script counts how often each rule got broken.

## License

[0BSD](license.md)
