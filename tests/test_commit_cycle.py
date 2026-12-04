"""Tests for skills/work-loop/workflows/commit-cycle.js, run with `python3 -m unittest`.

The script runs in tests/workflow_harness.js, which stands in for the workflow runtime and returns a set reply for
each agent label.
"""

import json
import os
import shutil
import subprocess
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCRIPT = os.path.join(ROOT, "skills", "work-loop", "workflows", "commit-cycle.js")
HARNESS = os.path.join(ROOT, "tests", "workflow_harness.js")
NODE = shutil.which("node") or "node"

ARGS = {
    "subject": "Add a parser for config files",
    "size": "L",
    "docs": "repo",
    "spec": "The tool reads a config file and prints the merged settings.",
    "houseBrief": "/repo/.git/work-loop/house.md",
    "briefs": "/skills/work-loop/references/stage-briefs.md",
    "ci": ["python3 -m unittest", "ruff check ."],
    "base": "main",
    "models": {
        "review": {"model": "review-model"},
        "work": {"model": "work-model"},
    },
}

PLAN = {
    "files": ["config.py", "tests/test_config.py"],
    "publicShape": "parse(text) -> dict",
    "tests": [{"name": "test_empty_file", "pins": "an empty file gives no settings"}],
    "risks": [],
    "docs": ["CHANGELOG.md"],
    "research": [{"source": "https://docs.python.org/3/library/tomllib.html", "date": "2026-11-16",
                  "finding": "tomllib parses TOML, 0 lines by hand"}],
}

REPLIES = {
    "plan": PLAN,
    "build": {"command": "python3 -m unittest tests.test_config", "tests": ["test_empty_file"],
              "assertion": "test_empty_file: expected {} but was None",
              "green": True, "staged": ["config.py", "tests/test_config.py"],
              "commands": [{"command": "python3 -m unittest", "lastLine": "OK"},
                           {"command": "ruff check .", "lastLine": "All checks passed!"}]},
    "adversarial": {"testsAdded": 4, "bugsFixed": [{"test": "test_bom", "fix": "strip the BOM"}], "green": True},
    "simplify": {"cuts": [{"what": "inlined read_text helper", "linesBefore": 12, "linesAfter": 3}],
                 "checked": "helpers, options, checks", "green": True},
    "style": {"format": 0, "lint": 0, "brief": {"passed": 12, "total": 12}, "siblings": ["env.py"], "green": True},
    "docs": {"docs": [{"file": "CHANGELOG.md", "change": "+1"}, {"file": "README.md", "none": "internal"}]},
    "review:all": {"verdict": "1 finding", "findings": [
        {"severity": "bug", "location": "config.py:4", "finding": "crashes on a BOM", "trigger": "\\ufeffa=1"}]},
    "review:correctness": {"verdict": "1 bug", "findings": [
        {"severity": "bug", "location": "config.py:4", "finding": "crashes on a BOM", "trigger": "\\ufeffa=1"}]},
    "review:design": {"verdict": "clean", "findings": [
        {"severity": "nit", "location": "config.py:1", "finding": "import order", "trigger": "line 1"}]},
    "review:tests": {"verdict": "clean", "findings": []},
    "review:prose": {"verdict": "1 prose", "findings": [
        {"severity": "prose", "location": "config.py:2", "finding": "comment says 'knows'", "trigger": "line 2"}]},
    "fix": {"fixed": [{"finding": "crashes on a BOM", "change": "strip the BOM"}],
            "rebutted": [{"finding": "comment says 'knows'", "why": "the line is a quote"}], "green": True},
}


def run(args=None, replies=None, **changes):
    payload = {"script": SCRIPT, "args": dict(args or ARGS, **changes), "replies": REPLIES if replies is None else replies}
    process = subprocess.run([NODE, HARNESS], input=json.dumps(payload), capture_output=True, encoding="utf-8")
    if process.returncode != 0:
        raise AssertionError(process.stderr)
    return json.loads(process.stdout)


def labels(output):
    return [call["label"] for call in output["calls"]]


def stages(output):
    return [record["stage"] for record in output["result"]["records"]]


def proof(output, stage):
    return next(record["proof"] for record in output["result"]["records"] if record["stage"] == stage)


def skips(output):
    return [record["proof"] for record in output["result"]["records"] if record["stage"] == "skip"]


def call(output, label):
    return next(item for item in output["calls"] if item["label"] == label)


def replies_with(**changes):
    replies = dict(REPLIES)
    replies.update(changes)
    return replies


@unittest.skipIf(shutil.which("node") is None, "node is not installed")
class Stages(unittest.TestCase):
    # An L commit runs every agent stage: docs before the review, 4 review lenses at the same time, a fix round for
    # the findings, then the polish.
    def test_L_runs_every_stage_in_order(self):
        output = run()

        self.assertIsNone(output["error"])
        self.assertEqual(output["result"]["status"], "done")
        self.assertEqual(labels(output), ["plan", "build", "adversarial", "docs", "review:correctness",
                                          "review:design", "review:tests", "review:prose", "fix", "simplify", "style"])
        self.assertEqual(stages(output), ["plan", "build", "adv", "docs", "review", "fix", "simplify", "style"])

    # M has no polish, but its docs come before the review too.
    def test_M_runs_plan_build_attack_docs_1_review_and_fix(self):
        output = run(size="M")

        self.assertEqual(output["result"]["status"], "done")
        self.assertEqual(labels(output), ["plan", "build", "adversarial", "docs", "review:all", "fix"])

    def test_polish_runs_after_fix(self):
        order = labels(run())

        self.assertLess(order.index("fix"), order.index("simplify"))
        self.assertLess(order.index("simplify"), order.index("style"))

    def test_polish_runs_without_findings(self):
        replies = replies_with(**{
            "review:correctness": {"verdict": "clean", "findings": []},
            "review:prose": {"verdict": "clean", "findings": []},
        })

        self.assertEqual(labels(run(replies=replies))[-2:], ["simplify", "style"])

    # S and trivial commits go by hand, so the script stops before it starts an agent.
    def test_S_and_trivial_stop_before_any_agent(self):
        for size in ("S", "trivial"):
            with self.subTest(size=size):
                output = run(size=size)
                self.assertEqual(output["result"]["status"], "stopped")
                self.assertIn("by hand", output["result"]["reason"])
                self.assertEqual(output["calls"], [])

    # A stage with nothing to do starts no agent and only gets a skip record with the reason.
    def test_fix_is_skipped_without_findings_above_nit(self):
        replies = replies_with(**{
            "review:correctness": {"verdict": "clean", "findings": []},
            "review:prose": {"verdict": "clean", "findings": []},
            "review:all": {"verdict": "clean", "findings": [
                {"severity": "nit", "location": "config.py:1", "finding": "import order", "trigger": "line 1"}]},
        })
        for size in ("M", "L"):
            with self.subTest(size=size):
                output = run(size=size, replies=replies)
                self.assertNotIn("fix", labels(output))
                self.assertNotIn("fix", stages(output))
                self.assertEqual(skips(output), ["fix: no findings"])

    def test_docs_is_skipped_at_docs_repo_when_the_plan_lists_no_doc(self):
        replies = replies_with(plan=dict(PLAN, docs=[]))
        for size in ("M", "L"):
            with self.subTest(size=size):
                output = run(size=size, replies=replies)
                self.assertNotIn("docs", labels(output))
                self.assertNotIn("docs", stages(output))
                self.assertEqual(skips(output), ["docs: no doc affected"])

    # The plan comes before any code, so at docs on the docs agent always runs and may return a reason for no change.
    def test_docs_on_runs_the_docs_agent_even_when_the_plan_lists_no_doc(self):
        output = run(docs="on", replies=replies_with(plan=dict(PLAN, docs=[])))

        self.assertIn("docs", labels(output))
        self.assertEqual(skips(output), [])

    def test_docs_off_skips_the_docs_stage(self):
        for size in ("M", "L"):
            with self.subTest(size=size):
                output = run(size=size, docs="off")
                self.assertNotIn("docs", labels(output))
                self.assertEqual(skips(output), ["docs: docs off"])

    def test_unknown_docs_value_stops_before_any_agent(self):
        output = run(docs="always")

        self.assertEqual(output["result"]["status"], "stopped")
        self.assertIn("always", output["result"]["reason"])
        self.assertEqual(output["calls"], [])

    def test_plan_lists_the_docs_the_change_affects(self):
        schema = call(run(), "plan")["schema"]

        self.assertIn("docs", schema["required"])

    # The driver shows the nits in the gate, where the user decides on them.
    def test_nits_come_back_for_the_gate(self):
        output = run()

        self.assertEqual([nit["finding"] for nit in output["result"]["nits"]], ["import order"])

    # The fix agent gets the findings it has to judge and not the nits.
    def test_fix_gets_the_findings_above_nit(self):
        prompt = call(run(), "fix")["prompt"]

        self.assertIn("crashes on a BOM", prompt)
        self.assertIn("comment says 'knows'", prompt)
        self.assertNotIn("import order", prompt)


@unittest.skipIf(shutil.which("node") is None, "node is not installed")
class Records(unittest.TestCase):
    # The failure line comes word for word, so the record shows the test failed before the code existed.
    def test_build_record_has_the_failure_line_and_the_last_lines(self):
        self.assertEqual(proof(run(), "build"),
                         "fails: test_empty_file: expected {} but was None; passes: OK; All checks passed!")

    def test_records_follow_the_proof_forms(self):
        output = run()

        self.assertEqual(proof(output, "plan"), "2 files, 1 tests, 1 sources")
        self.assertEqual(proof(output, "adv"), "+4 tests, 1 bugs fixed")
        self.assertEqual(proof(output, "simplify"), "-9 lines, 1 cuts")
        self.assertEqual(proof(output, "style"), "format 0, lint 0, brief 12/12, sibling 1 files")
        self.assertEqual(proof(output, "docs"), "CHANGELOG.md +1, README.md none: internal")
        self.assertEqual(proof(output, "review"), "3 findings, 2 above nit")
        self.assertEqual(proof(output, "fix"), "1 fixed, 1 rebutted")

    def test_simplify_without_cuts_records_what_it_checked(self):
        replies = replies_with(simplify={"cuts": [], "checked": "helpers and options", "green": True})

        self.assertEqual(proof(run(replies=replies), "simplify"), "none, checked helpers and options")

    def test_docs_without_changes_records_the_reason(self):
        replies = replies_with(docs={"docs": [{"file": "CHANGELOG.md", "none": "test only"}]})

        self.assertEqual(proof(run(replies=replies), "docs"), "none: CHANGELOG.md: test only")

    def test_docs_without_changes_lists_every_reason(self):
        replies = replies_with(docs={"docs": [{"file": "CHANGELOG.md", "none": "test only"},
                                              {"file": "README.md", "none": "internal"}]})

        self.assertEqual(proof(run(replies=replies), "docs"), "none: CHANGELOG.md: test only, README.md: internal")

    def test_simplify_that_adds_lines_records_a_plus(self):
        replies = replies_with(simplify={"cuts": [{"what": "split the parse loop", "linesBefore": 4, "linesAfter": 7}],
                                         "checked": "helpers", "green": True})

        self.assertEqual(proof(run(replies=replies), "simplify"), "+3 lines, 1 cuts")


@unittest.skipIf(shutil.which("node") is None, "node is not installed")
class Stops(unittest.TestCase):
    def test_build_without_a_failing_test_stops_before_the_attack(self):
        replies = replies_with(build=dict(REPLIES["build"], assertion=" "))
        output = run(replies=replies)

        self.assertEqual(output["result"]["status"], "stopped")
        self.assertEqual(output["result"]["stage"], "build")
        self.assertEqual(labels(output), ["plan", "build"])
        self.assertEqual(stages(output), ["plan"])

    def test_build_that_isnt_green_stops_with_the_last_lines(self):
        replies = replies_with(build=dict(REPLIES["build"], green=False, staged=[],
                                          commands=[{"command": "python3 -m unittest", "lastLine": "FAILED (failures=1)"}]))
        output = run(replies=replies)

        self.assertEqual(output["result"]["stage"], "build")
        self.assertIn("FAILED (failures=1)", output["result"]["reason"])
        self.assertNotIn("adversarial", labels(output))

    # The reply judges every finding, so only the failing CI commands can stop it.
    def test_fix_that_isnt_green_stops(self):
        replies = replies_with(fix=dict(REPLIES["fix"], green=False))
        output = run(replies=replies)

        self.assertEqual(output["result"]["status"], "stopped")
        self.assertEqual(output["result"]["stage"], "fix")
        self.assertIn("CI commands fail", output["result"]["reason"])

    # Every finding above nit comes back as fixed or rebutted, so none of them gets lost or put off.
    def test_fix_that_leaves_out_a_finding_stops(self):
        replies = replies_with(fix={"fixed": [{"finding": "crashes on a BOM", "change": "strip the BOM"}],
                                    "rebutted": [], "green": True})
        output = run(replies=replies)

        self.assertEqual(output["result"]["stage"], "fix")
        self.assertIn("1 of 2 findings", output["result"]["reason"])
        self.assertNotIn("fix", stages(output))

    def test_agent_that_doesnt_return_stops(self):
        output = run(replies=replies_with(simplify=None))

        self.assertEqual(output["result"]["stage"], "simplify")
        self.assertNotIn("style", labels(output))
        for label in ["plan", "build", "fix"]:
            with self.subTest(label=label):
                output = run(replies=replies_with(**{label: None}))
                self.assertEqual(output["result"]["stage"], label)
                self.assertIn("didn't return", output["result"]["reason"])

    def test_attack_that_isnt_green_stops_before_the_review(self):
        replies = replies_with(adversarial={"testsAdded": 2, "bugsFixed": [], "green": False})
        output = run(replies=replies)

        self.assertEqual(output["result"]["stage"], "adversarial")
        self.assertNotIn("review:correctness", labels(output))

    def test_review_lens_that_doesnt_return_stops_before_fix(self):
        output = run(replies=replies_with(**{"review:design": None}))

        self.assertEqual(output["result"]["stage"], "review")
        self.assertNotIn("fix", labels(output))

    # Plan and review agents always get their model by name, so a missing review model stops before any agent starts.
    def test_missing_review_model_stops_before_any_agent(self):
        for size in ("M", "L"):
            with self.subTest(size=size):
                output = run(size=size, models={"work": {"model": "work-model"}})
                self.assertEqual(output["result"]["status"], "stopped")
                self.assertIn("review model", output["result"]["reason"])
                self.assertEqual(output["calls"], [])

    # Without a work model the work stages run on the session's model.
    def test_missing_work_model_runs_the_work_on_the_session_model(self):
        output = run(models={"review": {"model": "review-model"}})

        self.assertEqual(output["result"]["status"], "done")
        self.assertNotIn("model", call(output, "build"))

    def test_unknown_size_stops_before_any_agent(self):
        output = run(size="huge")

        self.assertEqual(output["result"]["status"], "stopped")
        self.assertIn("huge", output["result"]["reason"])
        self.assertEqual(output["calls"], [])

    def test_missing_ci_commands_stop_before_any_agent(self):
        output = run(ci=[])

        self.assertEqual(output["result"]["status"], "stopped")
        self.assertEqual(output["calls"], [])


@unittest.skipIf(shutil.which("node") is None, "node is not installed")
class Agents(unittest.TestCase):
    def test_plan_and_review_run_on_the_review_model_at_low_effort(self):
        output = run()

        for label in ["plan", "review:correctness", "review:design", "review:tests", "review:prose"]:
            with self.subTest(label=label):
                self.assertEqual(call(output, label)["model"], "review-model")
                self.assertEqual(call(output, label)["effort"], "low")

    def test_work_stages_run_on_the_work_model(self):
        output = run()

        for label in ["build", "adversarial", "docs", "fix", "simplify", "style"]:
            with self.subTest(label=label):
                self.assertEqual(call(output, label)["model"], "work-model")
                self.assertNotIn("effort", call(output, label))

    def test_effort_given_by_the_driver_wins(self):
        output = run(models={"review": {"model": "review-model", "effort": "high"},
                             "work": {"model": "work-model", "effort": "medium"}})

        self.assertEqual(call(output, "plan")["effort"], "high")
        self.assertEqual(call(output, "build")["effort"], "medium")

    def test_fix_returns_rebutted_not_skipped(self):
        schema = call(run(), "fix")["schema"]

        self.assertIn("rebutted", schema["required"])
        self.assertNotIn("skipped", schema["properties"])

    def test_each_stage_runs_as_its_plugin_agent(self):
        for item in run()["calls"]:
            stage = item["label"].split(":")[0]
            with self.subTest(label=item["label"]):
                self.assertEqual(item["agentType"], f"work-loop:stage-{stage}")

    def test_every_prompt_has_the_inputs_of_every_stage(self):
        for item in run()["calls"]:
            with self.subTest(label=item["label"]):
                for text in [ARGS["subject"], ARGS["spec"], ARGS["houseBrief"], ARGS["briefs"], "ruff check .",
                             "size L", "main"]:
                    self.assertIn(text, item["prompt"])

    # The runtime checks each reply against its schema, so a schema that goes away lets a broken reply through.
    def test_every_agent_gets_a_schema_for_its_reply(self):
        output = run()

        for item in output["calls"]:
            with self.subTest(label=item["label"]):
                self.assertEqual(item["schema"]["type"], "object")
                self.assertTrue(item["schema"]["required"])

    # An empty list would give an empty proof, which ledger.js doesn't take.
    def test_lists_behind_a_proof_need_at_least_1_item(self):
        output = run()

        self.assertEqual(call(output, "plan")["schema"]["properties"]["research"]["minItems"], 1)
        self.assertEqual(call(output, "build")["schema"]["properties"]["commands"]["minItems"], 1)
        self.assertEqual(call(output, "docs")["schema"]["properties"]["docs"]["minItems"], 1)

    def test_docs_entry_needs_a_change_or_a_reason(self):
        entry = call(run(), "docs")["schema"]["properties"]["docs"]["items"]

        self.assertEqual(entry["anyOf"], [{"required": ["change"]}, {"required": ["none"]}])

    def test_later_stages_get_the_plan_of_the_plan_stage(self):
        for item in run()["calls"][1:]:
            with self.subTest(label=item["label"]):
                self.assertIn("test_empty_file", item["prompt"])

    def test_review_lenses_name_their_lens(self):
        output = run()

        for lens in ["correctness", "design", "tests", "prose"]:
            self.assertIn(f"Lens: {lens}", call(output, f"review:{lens}")["prompt"])
        self.assertIn("Lens: all", call(run(size="M"), "review:all")["prompt"])

    def test_agents_run_in_their_phases(self):
        output = run()

        self.assertEqual(output["phases"], [phase["title"] for phase in output["meta"]["phases"]])
        self.assertEqual(call(output, "plan")["phase"], "Plan")
        self.assertEqual(call(output, "review:design")["phase"], "Review")
        self.assertEqual(call(output, "adversarial")["phase"], "Attack")
        self.assertEqual(call(output, "style")["phase"], "Polish")


@unittest.skipIf(shutil.which("node") is None, "node is not installed")
class Resume(unittest.TestCase):
    # A relaunch with the same arguments sends the same prompts, so the runtime returns the saved results.
    def test_same_arguments_send_the_same_prompts(self):
        self.assertEqual(run()["calls"], run()["calls"])

    # The note goes only to the stage that stopped, so the stages before it keep their saved results.
    def test_resume_note_goes_only_to_its_stage(self):
        plain = run()["calls"]
        resumed = run(resumeNotes={"simplify": "the helper is already inlined"})["calls"]

        for before, after in zip(plain, resumed):
            if after["label"] == "simplify":
                self.assertNotEqual(before["prompt"], after["prompt"])
                self.assertIn("the helper is already inlined", after["prompt"])
            else:
                self.assertEqual(before["prompt"], after["prompt"])

    # A 2nd stop keeps the note of the 1st, so the stages that already ran on the 1st resume keep their saved results.
    def test_resume_notes_of_2_stages_leave_the_other_prompts_alone(self):
        first = run(resumeNotes={"adversarial": "2 tests are already written"})["calls"]
        second = run(resumeNotes={"adversarial": "2 tests are already written",
                                  "style": "the formatter already ran"})["calls"]

        for before, after in zip(first, second):
            if after["label"] == "style":
                self.assertIn("the formatter already ran", after["prompt"])
                self.assertNotEqual(before["prompt"], after["prompt"])
            else:
                self.assertEqual(before["prompt"], after["prompt"])
        self.assertIn("2 tests are already written", call({"calls": second}, "adversarial")["prompt"])

    def test_meta_is_named_and_described(self):
        meta = run()["meta"]

        self.assertEqual(meta["name"], "commit-cycle")
        self.assertTrue(meta["description"])


class Marketplace(unittest.TestCase):
    # The plugin's source is the repo root, so the work-loop entry points at its own workflows folder.
    def test_work_loop_ships_the_workflow(self):
        with open(os.path.join(ROOT, ".claude-plugin", "marketplace.json"), encoding="utf-8") as file:
            plugins = {plugin["name"]: plugin for plugin in json.load(file)["plugins"]}

        folder = os.path.join(ROOT, plugins["work-loop"]["workflows"])
        self.assertEqual(os.path.normpath(os.path.join(folder, "commit-cycle.js")), os.path.normpath(SCRIPT))
        for name, plugin in plugins.items():
            if name != "work-loop":
                with self.subTest(plugin=name):
                    self.assertNotIn("workflows", plugin)
                    self.assertFalse(os.path.exists(os.path.join(ROOT, "workflows")))


if __name__ == "__main__":
    unittest.main()
