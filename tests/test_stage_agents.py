"""Tests for the stage agents in skills/work-loop/agents, run with `python3 -m unittest`."""

import glob
import json
import os
import re
import shutil
import subprocess
import unittest

from manifests import PLUGIN

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
WORK_LOOP = os.path.join(ROOT, "skills", "work-loop")
AGENTS = os.path.join(WORK_LOOP, "agents")
BRIEFS = os.path.join(WORK_LOOP, "references", "stage-briefs.md")
DESIGN_RESEARCH = os.path.join(ROOT, "skills", "design-research", "SKILL.md")
GENERATOR = os.path.join(WORK_LOOP, "scripts", "generate-workflows.js")
BODY = os.path.join(WORK_LOOP, "scripts", "workflow-body.js")

# Skills that write or judge repo text and code. Plugin skills are named <plugin>:<skill>.
PRELOADED = [f"{PLUGIN['name']}:repo-writing", f"{PLUGIN['name']}:code-comments"]
# The planner researches before any code exists, so it also gets the research skill.
EXTRA_SKILLS = {"stage-plan": [f"{PLUGIN['name']}:design-research"]}
READ_ONLY_TOOLS = {"Read", "Grep", "Glob", "Bash"}
RESEARCH_TOOLS = READ_ONLY_TOOLS | {"WebSearch", "WebFetch"}


def read(path):
    with open(path, encoding="utf-8") as file:
        return file.read()


def frontmatter(text):
    match = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    assert match is not None, "the file doesn't start with a --- frontmatter block"
    fields, key = {}, None
    for line in match.group(1).splitlines():
        if line.startswith("  - ") and key:
            fields[key].append(line[4:].strip())
            continue
        key, _, value = line.partition(":")
        fields[key] = value.strip() or []
    return fields, match.group(2)


def briefs():
    return re.findall(r"^## (\S+)$", read(BRIEFS), re.M)


def agent_files():
    return sorted(glob.glob(os.path.join(AGENTS, "*.md")))


class StageAgents(unittest.TestCase):
    def test_every_brief_has_an_agent(self):
        names = [os.path.basename(path)[:-3] for path in agent_files()]
        self.assertEqual(sorted(names), sorted(f"stage-{brief}" for brief in briefs()))

    def test_frontmatter_names_the_file_and_preloads_the_writing_skills(self):
        for path in agent_files():
            fields, _ = frontmatter(read(path))
            with self.subTest(agent=os.path.basename(path)):
                self.assertEqual(fields["name"], os.path.basename(path)[:-3])
                self.assertTrue(fields["description"])
                self.assertNotIn(":", fields["name"])
                self.assertEqual(fields["skills"], PRELOADED + EXTRA_SKILLS.get(fields["name"], []))
                for skill in fields["skills"]:
                    self.assertTrue(os.path.exists(os.path.join(ROOT, "skills", skill.split(":")[1], "SKILL.md")), skill)

    # The plan brief points at numbered parts of design-research, so each "§<n> for <what>" has to match the heading of that part.
    def test_plan_brief_cites_design_research_headings(self):
        brief = read(BRIEFS).split("## plan\n", 1)[1].split("\n## ", 1)[0]
        headings = dict(re.findall(r"(?m)^## (\d+)\. (.+)$", read(DESIGN_RESEARCH)))
        cites = re.findall(r"§(\d+) for (?:the )?([a-z ]+)", brief)

        self.assertIn("design-research", brief)
        self.assertGreaterEqual(len(cites), 3)
        for number, topic in cites:
            with self.subTest(section=number):
                self.assertIn(number, headings)
                self.assertTrue(headings[number].lower().startswith(topic.strip()), headings[number])

    # A package or code that already exists can shrink what the repo owns, so every plan looks for one first. Items 3
    # to 5 of design-research §2 are sibling code, packages and the platform.
    def test_plan_brief_checks_for_packages(self):
        brief = read(BRIEFS).split("## plan\n", 1)[1].split("\n## ", 1)[0]
        places = read(DESIGN_RESEARCH).split("## 2. Where to look\n", 1)[1].split("\n## ", 1)[0]

        self.assertIn("§2 items 3 to 5", brief)
        self.assertEqual(re.findall(r"(?m)^([345])\. (\w+)", places), [("3", "Sibling"), ("4", "Packages"), ("5", "Platform")])

    # Stage agents only start through the workflow, so no agent tells the driver to start it by hand.
    def test_agents_only_start_through_the_workflow(self):
        for path in agent_files():
            fields, _ = frontmatter(read(path))
            with self.subTest(agent=fields["name"]):
                self.assertIn("work-loop workflows", fields["description"])
                self.assertNotIn("driver", fields["description"])

    # The body points at its section of the briefs, so a brief lives in 1 place.
    def test_body_points_at_its_brief(self):
        for path in agent_files():
            fields, body = frontmatter(read(path))
            stage = fields["name"].removeprefix("stage-")
            with self.subTest(agent=fields["name"]):
                self.assertIn("${CLAUDE_PLUGIN_ROOT}/skills/work-loop/references/stage-briefs.md", body)
                self.assertIn(f'"{stage}"', body)
                self.assertIn('"Every stage"', body)

    # A reviewer that can edit files isn't read-only.
    def test_reviewer_only_gets_read_tools(self):
        fields, _ = frontmatter(read(os.path.join(AGENTS, "stage-review.md")))
        tools = {tool.strip() for tool in fields["tools"].split(",")}

        self.assertEqual(tools, READ_ONLY_TOOLS)

    # The planner researches and plans before any code exists, so it gets the web but no edit tools.
    def test_planner_only_gets_read_tools(self):
        fields, _ = frontmatter(read(os.path.join(AGENTS, "stage-plan.md")))
        tools = {tool.strip() for tool in fields.get("tools", "Edit, Write").split(",")}

        self.assertEqual(tools, RESEARCH_TOOLS)


class Wiring(unittest.TestCase):
    # tests/test_commit_workflows.py requires node in CI.
    @unittest.skipIf(shutil.which("node") is None, "node is not installed")
    def test_workflows_run_each_stage_as_its_agent(self):
        listed = json.loads(subprocess.run(["node", GENERATOR, "--json"], capture_output=True, encoding="utf-8",
                                           check=True).stdout)

        self.assertIn(f"`{PLUGIN['name']}:stage-", read(BODY))
        for stage in {stage for workflow in listed for stage in workflow["config"]["stages"]}:
            with self.subTest(stage=stage):
                self.assertTrue(os.path.exists(os.path.join(AGENTS, f"stage-{stage}.md")))

    # Claude Code doesn't find the agent files by itself because they aren't in the agents folder of the repo root.
    def test_plugin_lists_every_agent(self):
        listed = sorted(os.path.normpath(os.path.join(ROOT, path)) for path in PLUGIN["agents"])

        self.assertEqual(listed, [os.path.normpath(path) for path in agent_files()])
        self.assertFalse(os.path.exists(os.path.join(ROOT, "agents")))

    def test_workflows_and_agents_in_texts_have_the_prefix_of_the_plugin(self):
        texts = glob.glob(os.path.join(ROOT, "*.md")) + glob.glob(os.path.join(ROOT, "skills", "**", "*.md"), recursive=True)
        names = [(os.path.relpath(path, ROOT), prefix, name) for path in texts
                 for prefix, name in re.findall(r"([\w-]+):((?:commit|pr|stage)-\w*)", read(path))]

        self.assertTrue(names)
        for path, prefix, name in names:
            with self.subTest(file=path, name=name):
                self.assertEqual(prefix, PLUGIN["name"])


if __name__ == "__main__":
    unittest.main()
