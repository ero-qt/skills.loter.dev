# Commit cycle

How the stages of [stages.md](stages.md) run, who writes their records and how a stopped run goes on. Every workflow uses these rules for the stages it runs.

## Who does what

You're the driver. You run the slice plan, the state check, the driver verify, the gate and the record yourself, because each of them needs the user, the chat or the final say. Stage agents run the rest: Plan, Build, Harden, Review and Fix, as far as the workflow has them. They only ever start through the workflow, never as agents you send yourself. [stage-briefs.md](stage-briefs.md) has the brief of each stage agent.

Start 1 run of the plugin's workflow of the size per S, M or L commit, like `/loter:commit-s`, always from its first stage. At scope `pr` 1 run of `pr-m` or `pr-l` covers the whole PR instead ([Scope](#scope)). Pass it `subject` (or `commits` in a pr workflow), `docs` (the knob), `sync` (the lines of `.git/work-loop/sync` as an array, without comments and blank lines, left out when the repo doesn't have that list), `spec`, `houseBrief`, `briefs` (the path of stage-briefs.md), `ci`, `base`, `ui` (true when the change touches a UI), `tests` (`affected` only when the user wants the test runs narrowed to the touched area, left out otherwise) and `models` with `review` and `work`. For `commit-s` and `commit-m`, pass the commit's entry of the PR plan as `spec`: the behavior, the first failing test, the files and the public shape from the research. It runs the agents of its workflow in order, with the review agents at the same time, and returns `status`, the `records` and the `nits` for the gate, a pr workflow also the `commits` with their hashes. A stop also returns the `stage` and the `reason`.

Start the workflow by its name first, like `loter:commit-s` as the `name` input of the Workflow tool. When the tool doesn't find that name, pass the script's file as `scriptPath`, which is `<skills>/work-loop/workflows/<name>.js`. When the tool fails on that path because the session can't read its folder, read the file and pass its text unchanged as `script`. The args are the same each way. Never copy a workflow script into the repo you work on.

A session without the Workflow tool can't run a size. Tell the user in the read-back and ask them to turn workflows on, or to let the work go by hand under the ground rule of SKILL.md §7, with the branch review of §8 as its review. At `autonomy: auto`, don't ask. Do the work by hand that way, and say so in the path line and in the report.

The path line of the read-back has the model of each role. Rank the models by what the session tells you about them, like the model list of the agent tool or the user's notes. When you can't tell which model is the strongest, run every role on the session's own model and say so in the path line. Pass each agent its model by name. Plan and review agents are always read-only.

The size and path line of the read-back is the yes for the stage agents of each commit, so don't ask again per commit. A commit that runs without a workflow gets that in its path line in place of a size: `opus agent` for trivial work, `by hand` for work you do yourself.

## Agent prompts

Every prompt that starts an agent (a stage agent, the trivial work agent, the branch reviewer, a fan-out) has this reminder: `Focus exclusively on work. Send no or very few messages between swaths of tool calls.` The workflow puts it in every stage prompt.

Everything written for an agent is in fragments, without articles or filler: prompts, briefs, job texts, agent files and the reports agents return. Text for people stays in full sentences: the readme, the changelog, `SKILL.md` and all repo text an agent writes.

## Trivial work

Trivial work is the row without a size in the table of [SKILL.md](../SKILL.md#size-and-path). Start 1 subagent with the Agent tool: the general agent, model `opus`. Don't make the change yourself. Its prompt:

```text
Focus exclusively on work. Send no or very few messages between swaths of tool calls.
Job: <change in 1 line>. Trivial: no logic change, no test first.
Repo: <path>, branch <branch>. House brief: <path>.
CI commands:
- <command>
Sync items: <lines of .git/work-loop/sync>. Handle each by "docs" part of "harden" in <path of stage-briefs.md>.
Do change, doc change if house brief wants one, then closing chain of "Every stage" in <path of stage-briefs.md>. Hand back staged, never commit.
Report terse full: staged paths, last line of each command, 1 answer per sync item that applies (`<target>: <change>` or `<target>: none: <reason>`), or red + reason.
```

Leave out both sync parts when the repo doesn't have the list or `docs` is `off`. Then verify, gate and record as for every commit. Once the report is there, write each of its sync answers as its own record before the commit, `ledger.js add sync "<answer>"`. Never fill in a reason ahead of the report. A red report stops the commit: show the user the reason.

At `autonomy: auto` the user doesn't look at the diff before the commit, so you're its reviewer. Before you commit, read the whole staged diff yourself and check it against:

- each line of the house brief
- the subject, which follows repo-writing §4 and covers every staged path
- the docs, also the ones outside the diff that the change made wrong
- the sync answers, by the sync item of [review-checklist.md](review-checklist.md#claims)

Correct a wrong subject yourself. Send every other repair to the agent that did the work or to a new opus agent, then read the new diff the same way. Never start a review agent for it. Then write 1 record, like `review: 2 findings, 2 fixed`, and commit. The final report has 1 line per finding with what happened to it.

## Scope

The `scope` knob picks what 1 run covers: `commit` (the default) or `pr`, the whole PR. The user can pick the other scope for 1 PR when they answer the `Go?` of the PR plan. That choice isn't written to the knobs file. The path line of the read-back shows the workflow and with it the scope.

1. Write the PR plan of SKILL.md §6 as always. Its `Go?` also covers the local commits of the run.
2. Start 1 run of the pr workflow that SKILL.md picks by the largest commit, with `commits`, the series in order, each with its `subject`.
3. Plan returns 1 entry per commit. Build runs once per commit in order, as `build:1`, `build:2` and so on. Each Build agent writes the failing test first, then the code and the doc change of its commit, and commits it.
4. Harden, Review and Fix run once on `<base>..HEAD`. Harden and Fix commit each repair as a fixup of the commit it repairs.
5. After the run, fold the fixups by [reflow.md](reflow.md). The branch isn't pushed yet, so the fold doesn't need a gate.
6. When the fold gave the commits new hashes, put them in place of the ones the run returned, in the order of the series. Write 1 `build` and 1 `commit` record per commit. Then show the whole series at 1 gate, 1 line per commit. When the user corrects a commit, make a fixup, fold it and show the gate again.

Skip the branch review of SKILL.md §8 after a run of scope `pr`, because the Review of the run already read the whole branch. A [trivial](#trivial-work) commit stops Build because it can't have a failing test. Give it to the opus agent before or after the run, or run that series at scope `commit`. When commits are signed, an agent's commit waits for the passphrase. Never commit unsigned instead. When signing is on and the user is away, start the run at scope `commit` instead.

## Records

Write 1 ledger record per stage with `ledger.js add`, in order, from what the agent returned. The proof column of stages.md has the stage and the text. The record is the proof, so don't write it before the stage is done.

The first L commit of a branch writes a record for each of the 10 stages. Later commits skip `slice`. A stage the workflow doesn't have doesn't write a record, unless you dropped it by choice. That stage and a stage of the workflow with nothing to do write a skip record. The text under the stages table of stages.md lists when.

## Stops

A stage that can't reach its proof stops the cycle. That happens when Build has no test that fails first, when an agent doesn't return, or when a writing agent can't get its closing chain green. A writing agent repairs what fails and runs its chain again by itself. A stop for red means it couldn't, with its `reason` in the stop. Don't run the next stage. Fix the cause or show the user the stage, the reason and the last log lines.

To run the stopped stage again, relaunch the workflow with `resumeFromRunId` and a resume note for that stage. Without the note the saved result comes back and the run stops at the same place.

## Setup

Run it once per repo, when the repo doesn't have a house brief yet. When the brief lists open items and auto mode is off, run it again for those items only. In a brief without a `sync` line, the sync list of step 4 is open too. `sync: not asked` is open again only when `house_style.py` prints `sync candidate` lines and `docs` isn't `off`. Check that once, in the first read-back after the repo got its first files or `docs` changed from `off`, and not at every task.

1. Run `python3 <skills>/repo-writing/scripts/house_style.py` and `node <skills>/work-ethic/scripts/knobs.js show`. When `knobs.js` warns that `LOTER_DATA` isn't set, find the folder of the plugin in `~/.claude/plugins/data` and pass it to every call with `--data`. Read `$(git rev-parse --git-common-dir)/work-loop/knobs.json` too: a knob in it is the repo's, any other one that `show` prints is the user's. Read the agents file, the contributing file, the editor and linter config and the CI commands. In a new empty folder the script can't read anything, so the repo doesn't settle any item.
2. Look for contradictions first: the repo's history or its rules use what a saved knob of the user turns off, or a rule bans what the knob turns on. A contradiction is an open item, and the question is which one counts in this repo. A knob of the repo is never a contradiction.
3. Take every other style item from the first of these that settles it: the user's words, the repo's saved knobs, a written rule of the repo, the user's saved knobs, what the script found. Don't ask about a settled item. `mixed` and `missing` don't settle anything. A style knob that `show` prints is always a saved choice, because these knobs don't have a default. Save a knob that a rule or the script settled for the repo right away, before any question: `node <skills>/work-ethic/scripts/knobs.js set <knob> <value>`, like `set trailers off` and `set signoff off` when the agents file bans both lines. An item without a knob, like the form of the commit subjects, only goes in the house brief.
4. Ask for everything that is still open, contradictions too, in 1 call of the question tool, with the recommended option first. When the tool takes fewer questions than are open, ask the rest in a 2nd call right after it. This is a turn of its own. Don't mention the size, path or branch of the task yet, and don't write a file. Only the knobs of step 3 are already saved. List the settled items above the questions, as the lines the brief will get. Without the question tool, the whole turn is the same questions as a numbered list, without `Go?`.
   - `trailers`, `signoff`, `dashes`, `curly-quotes` and `runtime-subjects`: 1 multi-select question for the open ones that the user never answered, what the commit guard should look for. Each open knob is 1 option, and when all 5 are open, dashes and curly quotes share 1. When only 1 is open, `none` is the 2nd option. Label of `runtime-subjects`: commit subjects that start with a run-time verb, like `make` or `allow`. Don't recommend an answer, because it's only taste. Say that the guard blocks the picked ones but only warns about such a subject, that the others stay allowed, in every repo, and that `none` is an answer too. After the answer, save the knobs of the picked options as `off` and the other knobs of the question as `on`, with `--user`.
   - A contradiction: a question of its own, whether this repo follows its history or rule or the user's saved choice. Save the answer without `--user`, so the choice for the other repos stays.
   - The form of the commit subjects: lowercase imperative, capital first word or Conventional Commits. When the repo doesn't settle the body either, say in each option that commits don't get a body.
   - New repo only: the license, MIT (recommended), 0BSD, Apache-2.0 or none yet.
   - New repo only: the changelog and the file names. `CHANGELOG.md` in [Keep a Changelog 2.0.0](https://keepachangelog.com/en/2.0.0/) form with [SemVer 2.0.0](https://semver.org/spec/v2.0.0.html) versions (recommended), the same with lowercase file names, or no changelog.
   - The sync list, when the script prints `sync candidate` lines, `docs` isn't `off`, `.git/work-loop/sync` doesn't exist and the house brief doesn't have `sync: list` or `sync: none`: which items have to stay in sync with every commit. A candidate is only a suggestion and never settles the item. Show the whole proposed list above the question, line by line: the candidates and `docs of other types`. Give a candidate a narrower trigger where the repo shows one, like `readme.md <- src/`. The trigger `new files` means added, deleted or renamed files. Say in 1 sentence that a commit stops until each item has a change or a reason. The options are this list (recommended) and no list, and the user can type changes to it.
5. Silence, or an ok without a pick, doesn't answer a question. The item stays open, so ask the same questions again. Never save or announce a value that counts unless the user objects, and never offer a set of values for a yes.
6. Save the answers. A new folder needs `git init` first. Write the sync list to `$(git rev-parse --git-common-dir)/work-loop/sync`, 1 item per line. A leading `/` matches only from the repo root. Then write the house brief and go on with the read-back. The brief gets `sync: list` when the repo has the list, `sync: none` when the user doesn't want one, and `sync: not asked` when step 4 had nothing to ask about it.

`spelling` is never asked and never an open item. The other knobs keep their defaults until the user changes one.

At `autonomy: auto`, don't ask, and don't make up or save a value for an open item, the sync list included. The saved knob doesn't settle a contradiction there either. Go on with the work that doesn't need an open item, without waiting for `Go?`, and leave work that does, like a license file, for later. Commits go on, also without a sync list: leave out trailers, sign-offs, dashes and curly quotes while their knob is open, and write the subjects by repo-writing §4 while their form or `runtime-subjects` is open. List the open items in the house brief, where the next session finds them, an unanswered sync list as `sync: open`, and in the report as still open, without a question, a default or a recommendation.

## House brief

Keep the house rules of a repo in `$(git rev-parse --git-common-dir)/work-loop/house.md`, 60 lines or fewer. Write it from what the setup read and settled, the corrections the user made in this repo and the defaults of these skills. A knob gets a line when it changes what an agent writes, like `signoff on`. Every stage agent gets its path, and the house style pass of Harden checks the diff against it line by line. Agents read it, so write it in fragments ([Agent prompts](#agent-prompts)).

Claude Code asks before the Write and Edit tools or a shell redirect change a file under `.git`, so write the brief while the user can answer. When the user corrects something, add the line to the brief in the same turn. After a compaction, read the brief before you ask the user anything about the repo.

## Resume

- At the start of each commit, write the inputs of the stage agents to the ledger as 1 `inputs` record next to the stage records, so a rerun after a crash doesn't have to dig them out of the chat.
- A long or unattended run keeps a living plan file. [slice-plan.md](slice-plan.md) has its form. Write its path in the `slice` record.
- A workflow run that stopped goes on with `resumeFromRunId`, the same arguments and `resumeNotes` with a note for the agent that stopped. Key it by the label of that agent, like `{"harden:polish": "the formatter already ran"}`, or by the stage to reach every agent of the stage. Keep the notes of earlier relaunches in it. The stages before return their saved results without running again, as long as the session is the same one.
- After a compaction or a resume, run `ledger.js show` and read the plan file. When `resumeFromRunId` can't work, like in another session, start a new run from the first stage with resume notes that the tree already has part of the work, so each agent keeps what's right instead of starting over.
- Work that is already in the tree, also when the user wrote it, doesn't change where the run starts. Start it at its first stage, like Build at S, with a resume note that lists the staged files. Build shows that the test fails without the fix, so don't prove that yourself or give the user commands for it.

## Cost

`commit-l` runs up to 9 agents, `commit-m` up to 5 and `commit-s` up to 3. `pr-l` runs up to 8 agents and `pr-m` up to 5, plus 1 Build agent per commit.

Keep the agents running at once to 9 or fewer, in a fan-out too. Run agents that build or test one at a time with capped parallelism. Read-only agents may run together but must not start processes.
