"""Tests for the stage briefs and the links of the work-loop skill, run with `python3 -m unittest`."""

import glob
import json
import os
import re
import shutil
import subprocess
import unittest

ROOT = os.path.join(os.path.dirname(__file__), "..")
WORK_LOOP = os.path.join(ROOT, "skills", "work-loop")
REFERENCES = os.path.join(WORK_LOOP, "references")
# The shared body of the workflow scripts and the generator that writes them with the config of each workflow.
BODY = os.path.join(WORK_LOOP, "scripts", "workflow-body.js")
GENERATOR = os.path.join(WORK_LOOP, "scripts", "generate-workflows.js")
# Stages whose agents write files. Each ends with the closing chain of "Every stage".
WRITING = ["build", "harden", "fix"]

# Rows of the stage table in stages.md, mapped to the brief that runs them. The driver runs the rows mapped to None.
STAGES = {
    "Slice plan": None,
    "State check": None,
    "Plan and research": "plan",
    "Build": "build",
    "Harden": "harden",
    "Review": "review",
    "Fix": "fix",
    "Driver verify": None,
    "Gate": None,
    "Record": None,
}


def read(path):
    with open(path, encoding="utf-8") as file:
        return file.read()


# Drops fenced blocks, because their links are examples.
def prose(text):
    return re.sub(r"^(`{3,}).*?^\1$", "", text, flags=re.S | re.M)


def section(text, heading):
    return text.split(f"## {heading}\n", 1)[1].split("\n## ", 1)[0]


# Returns the config of each workflow by name, with the scope, the size, the stages and the lenses. Skips the test
# without node, which tests/test_commit_workflows.py requires in CI.
def workflows():
    if shutil.which("node") is None:
        raise unittest.SkipTest("node is not installed")
    listed = json.loads(subprocess.run(["node", GENERATOR, "--json"], capture_output=True, encoding="utf-8",
                                       check=True).stdout)
    return {workflow["meta"]["name"]: workflow["config"] for workflow in listed}


# Counts the agents of a workflow other than Build. Harden runs 2 agents and Review 1 per lens.
def agents_besides_build(config):
    return sum({"harden": 2, "review": len(config["lenses"])}.get(stage, 1) for stage in config["stages"]
               if stage != "build")


def closing_chain(briefs):
    return section(briefs, "Every stage").split("### Closing chain\n", 1)[1]


def table_rows(text, heading):
    rows = [line for line in section(text, heading).splitlines() if line.startswith("| ") and not line.startswith("| Stage")]
    return [re.sub(r" \(.*\)$", "", row.split("|")[1].strip()) for row in rows]


class StageBriefs(unittest.TestCase):
    def test_every_stage_of_the_table_is_known(self):
        stages = read(os.path.join(REFERENCES, "stages.md"))
        self.assertEqual(table_rows(stages, "Stages per size"), list(STAGES))
        self.assertEqual(table_rows(stages, "What each stage does"), list(STAGES))

    def test_every_agent_stage_has_a_brief(self):
        briefs = read(os.path.join(REFERENCES, "stage-briefs.md"))
        sections = re.findall(r"^## (\S+)$", briefs, re.M)
        self.assertEqual(sections, [brief for brief in STAGES.values() if brief])

    # A lens reads its items from the checklist, so every section it lists has to exist there. A review with only these 4 lenses skips a section that none of them lists.
    def test_every_review_lens_names_sections_of_the_checklist(self):
        review = read(os.path.join(REFERENCES, "stage-briefs.md")).split("## review\n", 1)[1].split("\n## ", 1)[0]
        checklist = re.findall(r"^## (.+)$", read(os.path.join(REFERENCES, "review-checklist.md")), re.M)
        lenses = dict(re.findall(r"^- `(\w+)`: (.+)$", review, re.M))
        self.assertEqual(list(lenses), ["correctness", "design", "tests", "prose", "all"])
        covered = set()
        for lens in ["correctness", "design", "tests", "prose"]:
            with self.subTest(lens=lens):
                named = re.findall(r'"([^"]+)"', lenses[lens])
                self.assertTrue(named)
                self.assertLessEqual(set(named), set(checklist))
                covered |= set(named)
        self.assertEqual(covered, set(checklist))

    # The attack pass picks its tests from these angles, so a missing row is a kind of bug no stage looks for.
    # The workflow passes `UI: yes` for a change to a UI, which turns on the last 2 rows.
    def test_harden_brief_has_the_angle_table(self):
        brief = section(read(os.path.join(REFERENCES, "stage-briefs.md")), "harden")
        angles = [row.split("|")[1].strip() for row in brief.splitlines() if row.startswith("| ")][1:]

        self.assertEqual(angles, ["Boundaries", "Malformed input", "Concurrency", "Platform", "Resources",
                                  "2 sources of truth", "Order and state", "UI input", "UI layout"])
        self.assertIn("`UI: yes`", brief.split("### attack\n", 1)[1].split("\n### ", 1)[0])

    # Harden runs as 2 agents, and the workflow checks the fields of each reply against its schema.
    def test_harden_brief_names_the_reply_of_each_agent(self):
        intro = section(read(os.path.join(REFERENCES, "stage-briefs.md")), "harden").split("\n### ", 1)[0]

        for agent, fields in [("attack", ["testsAdded", "bugsFixed", "survived", "green"]),
                              ("polish", ["simplify", "style", "docs", "green"])]:
            reply = intro.split(f"{agent.capitalize()} agent returns ", 1)[1].split("\n", 1)[0]
            for field in fields:
                with self.subTest(agent=agent, field=field):
                    self.assertIn(f"`{field}`", reply)

    # Every writing agent ends with the same chain, so it lives once in "Every stage" and the sections point at it.
    def test_closing_chain_is_written_once(self):
        briefs = read(os.path.join(REFERENCES, "stage-briefs.md"))

        for text in ["git add -A", "tail", "prose_check.py --staged"]:
            with self.subTest(text=text):
                self.assertEqual(briefs.count(text), 1)

    # The user reads the staged diff as finished work, so a stage only stages what its checks already passed.
    def test_closing_chain_stages_last(self):
        chain = closing_chain(read(os.path.join(REFERENCES, "stage-briefs.md")))

        steps = ["Linter, formatter", "every CI command", "start again at 1", "Stage by explicit path",
                 "prose_check.py --staged", "Then restage", "Hand off"]
        places = [chain.find(step) for step in steps]
        self.assertNotIn(-1, places, dict(zip(steps, places)))
        self.assertEqual(places, sorted(places))

    # Work by hand follows the same order as the chain of the agents.
    def test_commit_loop_stages_before_the_prose_check(self):
        loop = section(read(os.path.join(WORK_LOOP, "SKILL.md")), "7. Commit loop")

        steps = ["Run the narrow tests", "Stage by explicit path", "prose_check.py --staged", "Present in this shape"]
        places = [loop.find(step) for step in steps]
        self.assertNotIn(-1, places, dict(zip(steps, places)))
        self.assertEqual(places, sorted(places))

    # Each writer ends with the chain and Review only reads. At scope commit the driver commits after its gate.
    def test_closing_chain_names_its_writers_and_the_hand_back(self):
        chain = closing_chain(read(os.path.join(REFERENCES, "stage-briefs.md")))

        for term in ["trivial work agent", "Build", "both Harden agents", "Fix", "Review never runs it",
                     "hand back staged, never commit"]:
            with self.subTest(term=term):
                self.assertIn(term, chain)

    # A run cut off with tail or head hides the failure and costs a rerun, so the chain keeps the whole output, and
    # every writing stage ends with it. Plan and review only read.
    def test_writing_stages_end_with_the_closing_chain(self):
        briefs = read(os.path.join(REFERENCES, "stage-briefs.md"))

        self.assertIn("whole output", closing_chain(briefs))
        for stage in WRITING:
            with self.subTest(stage=stage):
                self.assertIn("losing chain", section(briefs, stage))
        for stage in ["plan", "review"]:
            with self.subTest(stage=stage):
                self.assertNotIn("losing chain", section(briefs, stage))
        rows = [line for line in read(os.path.join(REFERENCES, "stages.md")).splitlines()
                if line.startswith("| Driver verify")]
        self.assertTrue(any("whole output" in row for row in rows))

    # Tests narrowed to the touched area miss a break elsewhere, so the whole CI runs unless the prompt opts out.
    def test_chain_runs_every_ci_command_unless_told(self):
        chain = closing_chain(read(os.path.join(REFERENCES, "stage-briefs.md")))

        self.assertIn("every CI command", chain)
        self.assertIn("`Tests: affected`", chain)

    # The workflow lists the passes in this order, and the brief has 1 part per pass so each pass reads only its own.
    def test_harden_brief_has_its_passes_in_order(self):
        brief = section(read(os.path.join(REFERENCES, "stage-briefs.md")), "harden")

        self.assertEqual(re.findall(r"^### (.+)$", brief, re.M), ["attack", "simplify", "style", "docs"])

    # A change can leave a readme, a reference or a doc comment elsewhere out of date, and only the docs pass looks there.
    def test_docs_pass_keeps_the_rest_in_sync(self):
        docs = section(read(os.path.join(REFERENCES, "stage-briefs.md")), "harden").split("### docs\n", 1)[1]

        for place in ["changelog", "readme", "references", "doc comments"]:
            with self.subTest(place=place):
                self.assertIn(place, docs)


class SizesAndTheWorkflow(unittest.TestCase):
    # The failing test comes first in every stage and by hand, so the rule sits in the part every agent reads.
    def test_every_stage_gets_the_failing_test_rule(self):
        self.assertIn("failing test", section(read(os.path.join(REFERENCES, "stage-briefs.md")), "Every stage"))

    # A size always runs as the workflow, so no text offers to run its stages as agents sent by hand or alone.
    def test_stages_only_run_in_the_workflow(self):
        cycle = read(os.path.join(REFERENCES, "cycle.md")).splitlines()

        self.assertFalse([line for line in cycle if line.startswith(("| Subagents", "| No subagents"))])
        self.assertNotIn("Without the workflow", read(os.path.join(REFERENCES, "stage-briefs.md")))
        self.assertNotIn("fix agent", read(os.path.join(REFERENCES, "reflow.md")))

    # A run of scope pr covers a whole PR, and the driver needs the steps around it in 1 place.
    def test_cycle_has_the_scope_section(self):
        self.assertIn("\n## Scope\n", read(os.path.join(REFERENCES, "cycle.md")))

    # A size is a level of the workflow, so naming one starts a run at its first stage and never the agents alone.
    def test_size_starts_the_workflow_at_its_first_stage(self):
        size_and_path = section(read(os.path.join(WORK_LOOP, "SKILL.md")), "Size and path")

        for term in ["first stage", "yourself", "in the middle", "already staged"]:
            with self.subTest(term=term):
                self.assertIn(term, size_and_path)
        resume = section(read(os.path.join(REFERENCES, "cycle.md")), "Resume")
        self.assertIn("doesn't change where the run starts", resume)

    # Work already in the tree still starts at Build. Its test passes at once, so Build needs a way to show the failure
    # without the fix that leaves the user's tree as it was.
    def test_build_shows_the_failure_of_a_fix_already_in_the_tree(self):
        build = section(read(os.path.join(REFERENCES, "stage-briefs.md")), "build")

        self.assertRegex(build, r"already in (the )?tree")
        for term in ["reverse-apply", "stash"]:
            with self.subTest(term=term):
                self.assertIn(term, build)

    # The failing test first holds in every stage and by hand, so SKILL.md states it once and the briefs point at it.
    def test_failing_test_first_is_1_ground_rule(self):
        skill = read(os.path.join(WORK_LOOP, "SKILL.md"))

        self.assertEqual(skill.count("Ground rule"), 1)
        self.assertIn("Ground rule", section(skill, "7. Commit loop"))
        self.assertIn("work-loop/SKILL.md` §7", section(read(os.path.join(REFERENCES, "stage-briefs.md")), "Every stage"))

    # A package or code that already exists can shrink what the repo owns, so the PR plan looks for one every time.
    def test_pr_plan_checks_for_packages(self):
        plan = section(read(os.path.join(WORK_LOOP, "SKILL.md")), "6. PR plan")

        self.assertRegex(plan, r"package[^\n]*\(design-research §2\)")

    # The read-back shows the workflow. The user sees a run of the whole PR before it starts.
    def test_path_line_shows_the_workflow(self):
        self.assertRegex(section(read(os.path.join(WORK_LOOP, "SKILL.md")), "Size and path"), r"Path: commit-s: ")
        self.assertRegex(section(read(os.path.join(REFERENCES, "cycle.md")), "Scope"), r"path line[^\n]*shows the workflow")

    # Each stage agent only reads its own section and "Every stage", so each one that works differently at scope pr
    # has its part there. Harden and Fix only need the fixup rule of "Every stage".
    def test_briefs_have_their_scope_pr_parts(self):
        briefs = read(os.path.join(REFERENCES, "stage-briefs.md"))

        for stage in ["plan", "build", "review"]:
            with self.subTest(stage=stage):
                self.assertIn("scope `pr`", section(briefs, stage))
        self.assertIn("`commit`", section(briefs, "build").split("\nReturn ", 1)[1])
        for term in ["--fixup", "<base>..HEAD", "git blame"]:
            with self.subTest(term=term):
                self.assertIn(term, section(briefs, "Every stage"))
        self.assertEqual(briefs.count("--fixup"), 1)

    # The driver takes the first row that fits. Trivial work comes first, because a rename of a public name or a typo
    # in a risky path would fit the M row too.
    def test_path_table_has_trivial_work_first_then_l_down(self):
        self.assertEqual(table_rows(read(os.path.join(WORK_LOOP, "SKILL.md")), "Size and path")[1:], ["none", "L", "M", "S"])

    # A small change to a risky path also fits the S row, so the rule only works in a row above S.
    def test_risky_path_is_at_least_m(self):
        rows = [line for line in section(read(os.path.join(WORK_LOOP, "SKILL.md")), "Size and path").splitlines()
                if "loses data" in line]

        self.assertEqual(len(rows), 1)
        self.assertRegex(rows[0], r"^\| M \|.*loses data or weakens security")


class Sync(unittest.TestCase):
    # The cost line and the workflows are 2 sources of truth for the number of agents of each workflow. A pr workflow
    # adds 1 Build agent per commit.
    def test_cost_matches_the_agents_of_the_workflows(self):
        configs = workflows()
        cost_line = section(read(os.path.join(REFERENCES, "cycle.md")), "Cost")
        cost = dict(re.findall(r"`([\w-]+)` (?:runs )?up to (\d+)", cost_line))

        self.assertEqual(set(cost), set(configs))
        self.assertIn("plus 1 Build agent per commit", cost_line)
        for name, config in configs.items():
            agents = agents_besides_build(config) + (1 if config["scope"] == "commit" else 0)
            with self.subTest(workflow=name):
                self.assertEqual(int(cost[name]), agents)

    # The columns of the stage table and the workflows are 2 sources of truth for the agent stages of each workflow.
    # Trivial work doesn't run a workflow. Its 1 opus agent does the work of Build.
    def test_stage_table_matches_the_workflows(self):
        configs = workflows()
        table = [line.split("|")[1:-1] for line in section(read(os.path.join(REFERENCES, "stages.md")), "Stages per size").splitlines()
                 if line.startswith("| ")]
        header = [cell.strip() for cell in table[0]][1:]
        rows = table[1:]

        self.assertEqual(header, ["trivial work", *configs])
        for column, name in enumerate(header, 1):
            agent_rows = [(STAGES[re.sub(r" \(.*\)$", "", row[0].strip())], row[column].strip()) for row in rows
                          if STAGES[re.sub(r" \(.*\)$", "", row[0].strip())] and row[column].strip()]
            with self.subTest(workflow=name):
                if name == "trivial work":
                    self.assertEqual(agent_rows, [("build", "opus agent")])
                    continue
                self.assertEqual([stage for stage, _ in agent_rows], configs[name]["stages"])
                review = dict(agent_rows)["review"]
                self.assertTrue(review.startswith(f"{len(configs[name]['lenses'])} agent"), review)

    # The size table of SKILL.md is what the driver reads. Each size row has its workflow, with the stages and
    # reviewers of that workflow. The row without a size has the opus agent and no stages.
    def test_size_table_matches_the_workflows(self):
        configs = workflows()
        skill = read(os.path.join(WORK_LOOP, "SKILL.md"))
        rows = [line.split("|")[1:-1] for line in section(skill, "Size and path").splitlines() if line.startswith("| ")][1:]

        paths = {row[0].strip(): row for row in rows}
        none = paths.pop("none")
        self.assertEqual([cell.strip() for cell in none[2:]], ["1 opus agent", "none"])
        self.assertEqual(set(paths), {config["size"] for config in configs.values() if config["scope"] == "commit"})
        for size, _, workflow, listed in paths.values():
            size, workflow = size.strip(), workflow.strip().strip("`")
            items = [item.strip() for item in listed.split(", ")]
            with self.subTest(size=size):
                self.assertEqual((configs[workflow]["scope"], configs[workflow]["size"]), ("commit", size))
                for item in items:
                    self.assertRegex(item, r"^(Plan|Plan in depth|Build|Harden|Review \(\d reviewers?\)|Fix)$")
                self.assertEqual([item.split()[0].lower() for item in items], configs[workflow]["stages"])
                self.assertIn(f"Review ({len(configs[workflow]['lenses'])} reviewer", listed)

    # The example line of the read-back repeats the size, the workflow and the stages of a table row.
    def test_example_path_line_matches_the_workflow(self):
        configs = workflows()
        text = section(read(os.path.join(WORK_LOOP, "SKILL.md")), "Size and path")
        example = re.search(r"`size: (\w+) \([^)]+\)\. Path: ([\w-]+): ([\w, ]+)\.", text)

        assert example is not None, "example path line not found in Size and path"
        size, workflow, stages = example.groups()
        self.assertEqual(configs[workflow]["size"], size)
        self.assertEqual(stages.lower().split(", "), configs[workflow]["stages"])

    # The driver picks the pr workflow by the largest commit of the series. A series of S commits runs pr-m, because
    # no pr workflow exists for S.
    def test_size_and_path_picks_the_pr_workflow(self):
        configs = workflows()
        sentences = re.split(r"(?<=\.) ", section(read(os.path.join(WORK_LOOP, "SKILL.md")), "Size and path"))
        rule = [sentence for sentence in sentences if "scope `pr`" in sentence and "largest" in sentence]

        self.assertEqual(sorted(name for name, config in configs.items() if config["scope"] == "pr"), ["pr-l", "pr-m"])
        self.assertEqual(len(rule), 1, sentences)
        for term in ["`pr-l`", "is L", "`pr-m`", "every commit is S"]:
            with self.subTest(term=term):
                self.assertIn(term, rule[0])

    # A stage dropped by choice isn't an argument. A workflow stands in only when it runs the same agents as the size
    # without that stage, and stages.md lists each such pair. Every other drop goes by hand.
    def test_stage_dropped_by_choice_names_each_smaller_workflow(self):
        configs = workflows()
        stages = read(os.path.join(REFERENCES, "stages.md"))
        smaller = {}
        for name, config in configs.items():
            for stage in config["stages"]:
                rest = [kept for kept in config["stages"] if kept != stage]
                for other, candidate in configs.items():
                    same_polish = "harden" not in rest or candidate["polish"] == config["polish"]
                    if (candidate["scope"], candidate["stages"], candidate["lenses"]) == (config["scope"], rest, config["lenses"]) and same_polish:
                        smaller[(config["size"], stage)] = other

        self.assertEqual(smaller, {("M", "harden"): "commit-s"})
        self.assertIn("M without Harden runs `commit-s`", stages)
        self.assertIn("SKILL.md §7, with the branch review of §8", stages)


class Arguments(unittest.TestCase):
    # The driver passes what cycle.md lists, so an argument of the script missing there never gets passed.
    def test_cycle_names_every_argument_of_the_workflow(self):
        cycle = read(os.path.join(REFERENCES, "cycle.md"))

        for name in sorted(set(re.findall(r"\bargs\.(\w+)", read(BODY)))):
            with self.subTest(argument=name):
                self.assertIn(f"`{name}`", cycle)

    def test_cycle_starts_workflow_by_name_then_path_then_text(self):
        who = section(read(os.path.join(REFERENCES, "cycle.md")), "Who does what")
        routes = ["`name`", "`scriptPath`", "<skills>/work-loop/workflows/", "`script`"]

        for route in routes:
            self.assertIn(route, who)
        self.assertEqual([who.index(route) for route in routes], sorted(who.index(route) for route in routes))
        self.assertIn("Never copy a workflow script", who)


class AgentPrompts(unittest.TestCase):
    # The script, the reference and the template each have the reminder, and all 3 need the same wording.
    def test_focus_reminder_has_1_wording(self):
        cycle = read(os.path.join(REFERENCES, "cycle.md"))
        focus = re.search(r"^const FOCUS = '([^']+)'", read(BODY), re.M)
        first = re.search(r"^```text\n(.+)$", section(cycle, "Trivial work"), re.M)
        assert focus is not None, "FOCUS constant not found in the workflow body"
        assert first is not None, "prompt template not found in Trivial work"
        script = focus.group(1)
        template = first.group(1)

        self.assertIn(f"`{script}`", section(cycle, "Agent prompts"))
        for starter in ["stage agent", "trivial work agent", "branch reviewer", "fan-out"]:
            with self.subTest(starter=starter):
                self.assertIn(starter, section(cycle, "Agent prompts"))
        self.assertEqual(template, script)
        self.assertIn("fragments", section(cycle, "Agent prompts"))
        self.assertNotIn(script, read(os.path.join(WORK_LOOP, "SKILL.md")))
        self.assertNotIn(script, read(os.path.join(REFERENCES, "stage-briefs.md")))

    # Trivial work still needs its chain and its hand-back, so 1 opus agent does it and the main session doesn't.
    def test_trivial_work_goes_to_the_opus_agent(self):
        size_and_path = section(read(os.path.join(WORK_LOOP, "SKILL.md")), "Size and path")
        trivial = section(read(os.path.join(REFERENCES, "cycle.md")), "Trivial work")

        for term in ["opus", "never you", "`Path: opus agent", "(references/cycle.md#trivial-work)"]:
            with self.subTest(term=term):
                self.assertIn(term, size_and_path)
        for term in ["Agent tool", "general agent", "model `opus`", "yourself", "closing chain", "never commit",
                     "red + reason", "red report stops"]:
            with self.subTest(term=term):
                self.assertIn(term, trivial)
        self.assertNotIn("by hand", size_and_path)

    # Trivial work never goes by hand, so every place that routes it points at the opus agent.
    def test_trivial_work_routes_name_the_opus_agent(self):
        skill = read(os.path.join(WORK_LOOP, "SKILL.md"))
        scope = section(read(os.path.join(REFERENCES, "cycle.md")), "Scope")

        self.assertIn("`opus agent` in place of its size", section(skill, "6. PR plan"))
        self.assertIn("the opus agent -> present", section(skill, "The order"))
        self.assertIn("(#trivial-work)", scope)
        self.assertNotIn("by hand", scope)


class Links(unittest.TestCase):
    # A link to a file that doesn't exist sends Claude to read nothing.
    def test_every_relative_link_points_to_a_file(self):
        for path in glob.glob(os.path.join(WORK_LOOP, "**", "*.md"), recursive=True):
            for target in re.findall(r"\]\(([^)#]+)\)", prose(read(path))):
                if "://" in target:
                    continue
                with self.subTest(file=os.path.relpath(path, WORK_LOOP), link=target):
                    self.assertTrue(os.path.exists(os.path.join(os.path.dirname(path), target)))


if __name__ == "__main__":
    unittest.main()
