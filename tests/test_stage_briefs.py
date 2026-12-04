"""Tests for the stage briefs and the links of the work-loop skill, run with `python3 -m unittest`."""

import glob
import os
import re
import unittest

ROOT = os.path.join(os.path.dirname(__file__), "..")
WORK_LOOP = os.path.join(ROOT, "skills", "work-loop")
REFERENCES = os.path.join(WORK_LOOP, "references")
WORKFLOW = os.path.join(WORK_LOOP, "workflows", "commit-cycle.js")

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


# Returns the stages of each size and the review lenses of each size from the workflow script.
def workflow_sizes():
    script = read(WORKFLOW)
    stages = dict(re.findall(r"^  (\w): \[([^\]]*)\]", script.split("const STAGES = {", 1)[1].split("\n}", 1)[0], re.M))
    lenses = dict(re.findall(r"(\w): \[([^\]]*)\]", script.split("const LENSES = {", 1)[1].split("}", 1)[0]))
    names = lambda items: re.findall(r"'(\w+)'", items)
    return {size: names(items) for size, items in stages.items()}, {size: names(items) for size, items in lenses.items()}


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
            reply = intro.split(f"The {agent} agent returns ", 1)[1].split("\n", 1)[0]
            for field in fields:
                with self.subTest(agent=agent, field=field):
                    self.assertIn(f"`{field}`", reply)

    # A run cut off with tail or head hides the failure and costs a rerun, so every brief of a stage that runs tests asks for the whole output.
    def test_stages_that_run_tests_keep_the_whole_output(self):
        briefs = read(os.path.join(REFERENCES, "stage-briefs.md"))
        for stage in ["build", "harden", "fix"]:
            with self.subTest(stage=stage):
                section = briefs.split(f"## {stage}\n", 1)[1].split("\n## ", 1)[0]
                self.assertIn("whole output", section)
        rows = [line for line in read(os.path.join(REFERENCES, "stages.md")).splitlines()
                if line.startswith("| Driver verify")]
        self.assertTrue(any("whole output" in row for row in rows))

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


class Sync(unittest.TestCase):
    # The cost line and the workflow are 2 sources of truth for the number of agents of each size. Harden runs 2
    # agents and Review 1 per lens.
    def test_cost_matches_the_agents_of_the_workflow(self):
        stages, lenses = workflow_sizes()
        cost_line = section(read(os.path.join(REFERENCES, "cycle.md")), "Cost")
        cost = dict(re.findall(r"\b[Aa]n? ([SML]) commit (?:runs )?up to (\d+)", cost_line))

        self.assertEqual(set(cost), set(stages))
        for size, names in stages.items():
            agents = sum({"harden": 2, "review": len(lenses[size])}.get(stage, 1) for stage in names)
            with self.subTest(size=size):
                self.assertEqual(int(cost[size]), agents)

    # The size columns of the stage table and the workflow are 2 sources of truth for the agent stages of each size.
    # The by hand column has no agent stage, because work by hand starts no agent.
    def test_stage_table_matches_the_workflow(self):
        stages, lenses = workflow_sizes()
        rows = [line.split("|")[1:-1] for line in section(read(os.path.join(REFERENCES, "stages.md")), "Stages per size").splitlines()
                if line.startswith("| ") and not line.startswith("| Stage")]
        header = ["by hand", "S", "M", "L"]
        for column, size in enumerate(header, 1):
            agent_rows = [(STAGES[re.sub(r" \(.*\)$", "", row[0].strip())], row[column].strip()) for row in rows
                          if STAGES[re.sub(r" \(.*\)$", "", row[0].strip())] and row[column].strip()]
            with self.subTest(size=size):
                if size == "by hand":
                    self.assertEqual([stage for stage, _ in agent_rows], ["build"])
                    continue
                self.assertEqual([stage for stage, _ in agent_rows], stages[size])
                review = dict(agent_rows)["review"]
                self.assertTrue(review.startswith(f"{len(lenses[size])} agent"), review)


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
