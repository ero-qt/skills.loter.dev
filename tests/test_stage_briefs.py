"""Tests for the stage briefs and the links of the work-loop skill, run with `python3 -m unittest`."""

import glob
import os
import re
import unittest

WORK_LOOP = os.path.join(os.path.dirname(__file__), "..", "skills", "work-loop")
REFERENCES = os.path.join(WORK_LOOP, "references")

# Rows of the stage table in stages.md, mapped to the brief that runs them. The driver runs the rows mapped to None.
STAGES = {
    "Slice plan": None,
    "State check": None,
    "Plan and research": "plan",
    "Red test": "red",
    "Implement": "implement",
    "Attack tests": "adversarial",
    "Docs": "docs",
    "Review": "review",
    "Fix": "fix",
    "Simplify": "simplify",
    "House style": "style",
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


def table_rows(text, heading):
    section = text.split(f"## {heading}\n", 1)[1].split("\n## ", 1)[0]
    rows = [line for line in section.splitlines() if line.startswith("| ") and not line.startswith("| Stage")]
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

    # The attack stage picks its tests from these angles, so a missing row is a kind of bug no stage looks for.
    def test_adversarial_brief_has_the_angle_table(self):
        brief = read(os.path.join(REFERENCES, "stage-briefs.md")).split("## adversarial\n", 1)[1].split("\n## ", 1)[0]
        angles = [row.split("|")[1].strip() for row in brief.splitlines() if row.startswith("| ")][1:]

        self.assertEqual(angles, ["Boundaries", "Malformed input", "Concurrency", "Platform", "Resources",
                                  "2 sources of truth", "Order and state"])

    # A run cut off with tail or head hides the failure and costs a rerun, so every brief of a stage that runs tests asks for the whole output.
    def test_stages_that_run_tests_keep_the_whole_output(self):
        briefs = read(os.path.join(REFERENCES, "stage-briefs.md"))
        for stage in ["red", "implement", "adversarial", "fix"]:
            with self.subTest(stage=stage):
                section = briefs.split(f"## {stage}\n", 1)[1].split("\n## ", 1)[0]
                self.assertIn("whole output", section)
        rows = [line for line in read(os.path.join(REFERENCES, "stages.md")).splitlines()
                if line.startswith("| Driver verify")]
        self.assertTrue(any("whole output" in row for row in rows))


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
