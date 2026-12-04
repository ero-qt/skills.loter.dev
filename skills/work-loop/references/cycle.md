# Commit cycle

How the stages of [stages.md](stages.md) run, who writes their records and how a stopped run goes on. Every size uses these rules for the stages it runs.

## Who does what

You're the driver. You run the slice plan, the state check, the driver verify, the gate and the record yourself, because each of them needs the user, the chat or the final say. Stage agents run the rest: Plan, Build, Harden, Review and Fix, as far as the size has them. They only ever start through the workflow, never as agents you send yourself. [stage-briefs.md](stage-briefs.md) has the brief of each one.

Start 1 run of the plugin's `commit-cycle` workflow per S, M or L commit, as `/work-loop:commit-cycle`, always from its first stage. Pass it `subject`, `size`, `docs` (the knob), `skip` (each stage dropped by choice, with the reason), `spec`, `houseBrief`, `briefs` (the path of stage-briefs.md), `ci`, `base`, `ui` (true when the change touches a UI) and `models` with `review` and `work`. It runs the agents of the size in order, with the review agents at the same time, and returns `status`, the `records` and the `nits` for the gate. A stop also returns the `stage` and the `reason`. It stops at once for trivial work.

A session without the Workflow tool can't run a size. Tell the user in the read-back and ask them to turn workflows on, or to let the work go by hand under the ground rule of SKILL.md §7, with the branch review of §8 as its review.

The path line of the read-back has the model of each role. Rank the models by what the session tells you about them, like the model list of the agent tool or the user's notes. When you can't tell which model is the strongest, run every role on the session's own model and say so in the path line. Pass each agent its model by name. Plan and review agents are always read-only.

The size and path line of the read-back is the yes for the stage agents of each commit, so don't ask again per commit.

## Records

Write 1 ledger record per stage with `ledger.js add`, in order, from what the agent returned. The proof column of stages.md has the stage and the text. The record is the proof, so don't write it before the stage is done.

The first L commit of a branch writes a record for each of the 10 stages. Later commits skip `slice`. A stage that isn't part of the size doesn't write anything. A stage of the size that doesn't run writes a `skip` record. The text under the stages table of stages.md lists when.

## Stops

A stage that can't reach its proof stops the cycle. That happens when Build has no test that fails first, when a CI command still fails after Build, Harden or Fix, or when an agent doesn't return. Don't run the next stage. Fix the cause or show the user the stage, the reason and the last log lines.

To run the stopped stage again, relaunch the workflow with `resumeFromRunId` and a resume note for that stage. Without the note the saved result comes back and the run stops at the same place.

## House brief

Keep the house rules of a repo in `$(git rev-parse --git-common-dir)/work-loop/house.md`, 60 lines or fewer. Write it at the setup step of SKILL.md, from the agents file, the editor and linter config, the CI commands, the corrections the user made in this repo and the defaults of these skills. When the agents file bans commit trailers, run `set trailers off` of the work-ethic knob script while you write the brief. Every stage agent gets its path, and the house style pass of Harden checks the diff against it line by line.

Claude Code asks before the Write and Edit tools or a shell redirect change a file under `.git`, so write the brief while the user can answer. When the user corrects something, add the line to the brief in the same turn. After a compaction, read the brief before you ask the user anything about the repo.

## Resume

- At the start of each commit, write the inputs of the stage agents to the ledger as 1 `inputs` record next to the stage records, so a rerun after a crash doesn't have to dig them out of the chat.
- A long or unattended run keeps a living plan file. [slice-plan.md](slice-plan.md) has its form. Write its path in the `slice` record.
- A workflow run that stopped goes on with `resumeFromRunId`, the same arguments and `resumeNotes` with a note for the agent that stopped. Key it by the label of that agent, like `{"harden:polish": "the formatter already ran"}`, or by the stage to reach every agent of the stage. Keep the notes of earlier relaunches in it. The stages before return their saved results without running again, as long as the session is the same one.
- After a compaction or a resume, run `ledger.js show` and read the plan file. When `resumeFromRunId` can't work, like in another session, start a new run from the first stage with resume notes that the tree already has part of the work, so each agent keeps what's right instead of starting over.
- Work that is already in the tree, also when the user wrote it, doesn't change where the run starts. Start it at its first stage, like Build at S, with a resume note that lists the staged files. Build shows that the test fails without the fix, so don't prove that yourself or give the user commands for it.

## Cost

An L commit runs up to 9 agents, an M commit up to 6 and an S commit up to 3.
