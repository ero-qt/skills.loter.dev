"""Tests for the text of skills/design-research/SKILL.md, run with `python3 -m unittest`."""

import os
import re
import unittest

SKILL = os.path.join(os.path.dirname(__file__), "..", "skills", "design-research", "SKILL.md")


def section(heading):
    with open(SKILL, encoding="utf-8") as file:
        text = file.read()
    return text.split(f"## {heading}\n", 1)[1].split("\n## ", 1)[0]


class Depth(unittest.TestCase):
    def test_depth_points_at_the_path_table(self):
        depth = section("1. Depth")

        self.assertIn("`<skills>/work-loop/SKILL.md`", depth)
        self.assertNotRegex(depth, r"\d+ lines", "section 1 has its own size rule with a line count")


class DesignDecisions(unittest.TestCase):
    # A value that 2 parts need lives in 1 shared definition, so neither part copies it or reads it out of the other.
    def test_has_the_shared_definition_rule(self):
        bullets = [line for line in section("4. Design decisions").splitlines() if line.startswith("- ")]
        rule = [bullet for bullet in bullets if re.search(r"defined once|shared definition", bullet, re.I)]

        self.assertEqual(len(rule), 1, f"{len(rule)} bullets of section 4 say a shared value is defined once, but exactly 1 should")
        self.assertRegex(rule[0], r"(?i)cop(y|ies)")
        self.assertRegex(rule[0], r"(?i)second|2 or more")


if __name__ == "__main__":
    unittest.main()
