"""Tests that every skill is registered in the marketplace, the readme and the changelog, run with `python3 -m unittest`."""

import glob
import json
import os
import re
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SKILLS_DIR = os.path.join(ROOT, "skills")
SKILLS = sorted(os.path.basename(os.path.dirname(path)) for path in glob.glob(os.path.join(SKILLS_DIR, "*", "SKILL.md")))

# A path like `<skills>/repo-writing/scripts/prose_check.py`, up to the first space, backtick, quote or bracket.
CROSS_SKILL_PATH = re.compile(r"<skills>/([\w-]+)((?:/[^\s`'\")\]]*)?)")


def read(path):
    with open(path, encoding="utf-8") as file:
        return file.read()


def marketplace():
    return json.loads(read(os.path.join(ROOT, ".claude-plugin", "marketplace.json")))


def plugins():
    return {plugin["name"]: plugin for plugin in marketplace()["plugins"]}


class Registry(unittest.TestCase):
    def test_every_skill_has_a_plugin_entry(self):
        entries = plugins()

        self.assertEqual(sorted(entries), SKILLS)
        for skill in SKILLS:
            with self.subTest(skill=skill):
                self.assertEqual(entries[skill]["skills"], [f"./skills/{skill}"])

    def test_readme_has_install_line_and_list_entry_for_every_skill(self):
        readme = read(os.path.join(ROOT, "readme.md"))
        name = marketplace()["name"]
        for skill in SKILLS:
            with self.subTest(skill=skill):
                self.assertRegex(readme, rf"(?m)^/plugin install {re.escape(skill)}@{re.escape(name)}$")
                self.assertRegex(readme, rf"(?m)^- \[`{re.escape(skill)}`\]\(skills/{re.escape(skill)}/SKILL\.md\): \S")

    # The work-ethic plugin installs every other skill, so a new skill that isn't in its list doesn't get installed with it.
    def test_work_ethic_depends_on_every_other_skill(self):
        dependencies = plugins()["work-ethic"]["dependencies"]

        self.assertCountEqual(dependencies, [skill for skill in SKILLS if skill != "work-ethic"])

    # work-ethic answers which skill covers what, so its description and its table list every other skill.
    def test_work_ethic_lists_every_other_skill(self):
        text = read(os.path.join(SKILLS_DIR, "work-ethic", "SKILL.md"))
        match = re.search(r"(?m)^description: (.*)$", text)
        self.assertIsNotNone(match, "work-ethic SKILL.md doesn't have a description line")
        description = match.group(1) if match else ""
        table = text.split("## Which skill does what\n", 1)[1].split("\n## ", 1)[0]
        listed = {row.split("|")[2].strip() for row in table.splitlines() if row.startswith("| ")}
        for skill in SKILLS:
            if skill != "work-ethic":
                with self.subTest(skill=skill):
                    self.assertIn(skill, description)
                    self.assertIn(skill, listed)

    # A skill that isn't in a released version yet gets its entry under Unreleased, in any wording that starts with its name.
    def test_unreleased_section_names_every_new_skill(self):
        sections = re.split(r"(?m)^## ", read(os.path.join(ROOT, "changelog.md")))
        unreleased = [section for section in sections if section.startswith("[Unreleased]")]
        released = "".join(section for section in sections if re.match(r"\[\d", section))

        self.assertEqual(len(unreleased), 1)
        for skill in SKILLS:
            entry = rf"(?m)^- `{re.escape(skill)}`"
            if re.search(entry, released):
                continue
            with self.subTest(skill=skill):
                self.assertRegex(unreleased[0], entry)

    def test_plugin_dependencies_are_plugins(self):
        entries = plugins()
        for name, plugin in entries.items():
            for dependency in plugin.get("dependencies", []):
                with self.subTest(plugin=name, dependency=dependency):
                    self.assertIn(dependency, entries)
                    self.assertNotEqual(dependency, name)


class CrossSkillPaths(unittest.TestCase):
    # A path to another skill's file that doesn't exist sends Claude to read nothing.
    def test_cross_skill_paths_exist(self):
        found = 0
        for path in glob.glob(os.path.join(SKILLS_DIR, "**", "*.md"), recursive=True):
            for skill, rest in CROSS_SKILL_PATH.findall(read(path)):
                rest = rest.rstrip(".,:")
                if "<" in rest:
                    continue
                found += 1
                with self.subTest(file=os.path.relpath(path, ROOT), target=f"{skill}{rest}"):
                    self.assertTrue(os.path.exists(os.path.join(SKILLS_DIR, skill, *rest.split("/"))))

        self.assertGreater(found, 5)


if __name__ == "__main__":
    unittest.main()
