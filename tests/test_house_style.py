"""Tests for skills/repo-writing/scripts/house_style.py, run with `python3 -m unittest`."""

import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "skills", "repo-writing", "scripts",
                                      "house_style.py"))
SIGNOFF = "Signed-off-by: Test <test@example.com>"
KNOBS = ["trailers", "signoff", "dashes", "curly-quotes", "spelling", "runtime-subjects"]


class HouseStyleTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.repo = os.path.join(folder.name, "repo")
        self.env = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
        self.env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_CEILING_DIRECTORIES=self.folder,
                        GIT_AUTHOR_NAME="Test", GIT_AUTHOR_EMAIL="test@example.com",
                        GIT_COMMITTER_NAME="Test", GIT_COMMITTER_EMAIL="test@example.com")
        self.git("init", "-q", self.repo, cwd=self.folder)

    def git(self, *args, cwd=None, **env):
        subprocess.run(["git", *args], cwd=cwd or self.repo, env=dict(self.env, **env), check=True,
                       capture_output=True)

    def commit(self, subject, body="", times=1, **env):
        for _ in range(times):
            self.git("commit", "-q", "--allow-empty", "-m", f"{subject}\n\n{body}", **env)

    def track(self, name, text):
        path = os.path.join(self.repo, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as file:
            file.write(text if isinstance(text, bytes) else text.encode("utf-8"))
        self.git("add", "--", name)

    def run_script(self, *args, cwd=None):
        return subprocess.run([sys.executable, SCRIPT, *args], cwd=cwd or self.repo, env=self.env,
                              capture_output=True, encoding="utf-8")

    def read_style(self, *args, cwd=None):
        """Returns the output lines after a run that didn't fail."""
        result = self.run_script(*args, cwd=cwd)
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        return result.stdout.splitlines()

    def test_signed_off_history_is_found_as_signoff_on(self):
        self.commit("add item", SIGNOFF, times=8)
        self.commit("add item", times=4)

        self.assertIn("signoff: found on (Signed-off-by in 8/12 commits)", self.read_style())

    def test_signoff_under_2_of_3_is_mixed(self):
        self.commit("add item", SIGNOFF, times=7)
        self.commit("add item", times=4)

        self.assertIn("signoff: mixed (Signed-off-by in 7/11 commits)", self.read_style())

    def test_dco_in_the_contributing_file_is_found_as_signoff_on(self):
        self.track(".github/CONTRIBUTING.md", "Commits follow the DCO.\n")

        self.assertIn("signoff: found on (Signed-off-by in 0/0 commits, .github/CONTRIBUTING.md)", self.read_style())

    def test_dco_text_that_is_no_rule_of_the_repo_does_not_settle_signoff(self):
        for name, text in [("vendor/dep/CONTRIBUTING.md", "Sign your work per the DCO.\n"),
                           ("packages/dep/CONTRIBUTING.md", "Sign your work per the DCO.\n"),
                           ("CONTRIBUTING.md", "You don't need to sign a DCO.\n")]:
            with self.subTest(name):
                self.track(name, text)
                self.assertIn("signoff: missing (Signed-off-by in 0/0 commits)", self.read_style())

    def test_only_the_newest_50_commits_count(self):
        self.commit("Add item", SIGNOFF, times=30)
        self.commit("add item", times=50)

        lines = self.read_style()

        self.assertIn("signoff: missing (Signed-off-by in 0/50 commits)", lines)
        self.assertIn("subject: found plain lower (plain lower 50)", lines)

    def test_commits_that_are_no_sample_of_the_style_are_skipped(self):
        self.commit("add item")
        for subject in ["fixup! add item", "squash! add item", "amend! add item", 'Revert "add item"', "v1.2.3",
                        "1.2.3"]:
            self.commit(subject)
        self.commit("Bump item", GIT_AUTHOR_NAME="dependabot[bot]")
        self.git("checkout", "-q", "-b", "side", "HEAD~1")
        self.commit("add source")
        self.git("merge", "-q", "--no-ff", "-m", "Join side", "-")

        self.assertIn("2 commits read", self.read_style()[0])

    def test_empty_repo_is_all_missing(self):
        lines = self.read_style()

        self.assertIn("0 commits read", lines[0])
        for line in lines[1:-1]:
            self.assertIn(": missing", line)
        self.assertEqual(lines[-1], f"not settled by the repo: {', '.join(KNOBS)}")

    def test_few_commits_do_not_settle_the_subject_form(self):
        self.commit("add item", times=9)

        lines = self.read_style()

        self.assertIn("subject: missing (plain lower 9)", lines)
        self.assertIn("body: missing (body in 0/9 commits)", lines)

    def test_trailers_from_20_percent_on_are_found(self):
        self.commit("add item", times=8)
        self.commit("add item", "Co-authored-by: A <a@example.com>")
        self.commit("add item", "Generated with [Claude Code](https://example.com)")

        self.assertIn("trailers: found on (Co-Authored-By or generated-with in 2/10 commits)", self.read_style())

    def test_run_time_subjects_from_20_percent_on_are_found(self):
        self.commit("add item", times=8)
        self.commit("allow empty items")
        self.commit("parser: skip empty items")

        lines = self.read_style()

        self.assertIn("runtime-subjects: found on (run-time verb first in 2/10 commits)", lines)
        self.assertNotIn("runtime-subjects", lines[-1])

    def test_run_time_subjects_under_20_percent_are_mixed(self):
        self.commit("add item", times=9)
        self.commit("allow empty items")

        self.assertIn("runtime-subjects: mixed (run-time verb first in 1/10 commits)", self.read_style())

    def test_run_time_verb_after_the_first_word_does_not_count(self):
        self.commit("add item to skip empty sources", times=10)

        self.assertIn("runtime-subjects: missing (run-time verb first in 0/10 commits)", self.read_style())

    def test_body_line_about_a_trailer_is_no_trailer(self):
        self.commit("add item", "Co-authored-by: is no longer added.\n\nThe source needs it.", times=10)

        self.assertIn("trailers: missing (Co-Authored-By or generated-with in 0/10 commits)", self.read_style())

    def test_body_of_trailers_only_is_no_body(self):
        self.commit("add item", f"{SIGNOFF}\nReviewed-by: A <a@example.com>", times=10)

        self.assertIn("body: found subject only (body in 0/10 commits)", self.read_style())

    def test_text_right_above_a_signoff_is_a_body(self):
        self.commit("add item", f"The source needs it.\n{SIGNOFF}", times=10)

        self.assertIn("body: found body (body in 10/10 commits)", self.read_style())

    def test_cherry_pick_line_is_no_body(self):
        self.commit("add item", f"(cherry picked from commit {'a' * 40})\n{SIGNOFF}", times=10)

        self.assertIn("body: found subject only (body in 0/10 commits)", self.read_style())

    def test_log_settings_of_the_user_do_not_change_the_counts(self):
        self.commit("add item \u2014 source", SIGNOFF)
        self.git("config", "i18n.logOutputEncoding", "windows-1252")
        self.git("config", "log.showSignature", "true")

        lines = self.read_style()

        self.assertIn("dashes: mixed (prose files 0/0, lines 0, commit messages 1/1)", lines)
        self.assertIn("signoff: found on (Signed-off-by in 1/1 commits)", lines)

    def test_stray_dash_is_mixed(self):
        self.track("readme.md", "An item \u2014 a source.\n")
        for index in range(5):
            self.track(f"docs/{index}.md", "An item.\n")

        lines = self.read_style()

        self.assertIn("dashes: mixed (prose files 1/6, lines 1, commit messages 0/0)", lines)
        self.assertIn("dashes", lines[-1])

    def test_dashes_and_curly_quotes_in_use_are_found(self):
        self.track("readme.md", "An item \u2014 a \u201csource\u201d.\n" * 5)

        lines = self.read_style()

        self.assertIn("dashes: found on (prose files 1/1, lines 5, commit messages 0/0)", lines)
        self.assertIn("curly-quotes: found on (prose files 1/1, lines 5, commit messages 0/0)", lines)
        self.assertEqual(lines[-1], "not settled by the repo: trailers, signoff, spelling, runtime-subjects")

    def test_dashes_need_5_lines_and_20_percent_of_the_files(self):
        self.track("readme.md", "An item \u2014 a source.\n" * 4)
        self.assertIn("dashes: mixed (prose files 1/1, lines 4, commit messages 0/0)", self.read_style())

        self.track("readme.md", "An item \u2014 a source.\n" * 5)
        for index in range(4):
            self.track(f"docs/{index}.md", "An item.\n")
        self.assertIn("dashes: found on (prose files 1/5, lines 5, commit messages 0/0)", self.read_style())

        self.track("docs/4.md", "An item.\n")
        self.assertIn("dashes: mixed (prose files 1/6, lines 5, commit messages 0/0)", self.read_style())

    def test_marks_in_code_and_licenses_do_not_count(self):
        self.track("readme.md", "Use `a \u2014 b`.\n\n```\na \u2014 b\n```\n")
        self.track("LICENSE.md", "The item \u2014 as is.\n")

        self.assertIn("dashes: missing (prose files 0/1, lines 0, commit messages 0/0)", self.read_style())

    def test_vendored_files_and_txt_files_for_tools_do_not_count(self):
        for name in ["vendor/dep/readme.md", "vendor/dep/CONTRIBUTING.md", "node_modules/dep/readme.md",
                     "CMakeLists.txt", "requirements-dev.txt"]:
            self.track(name, "No dashes \u2014 at all.\n")
        self.track("docs/notes.txt", "An item.\n")

        lines = self.read_style()

        self.assertIn("dashes: missing (prose files 0/1, lines 0, commit messages 0/0)", lines)
        self.assertEqual([line for line in lines if line.startswith("says ")], [])

    def test_spelling_with_2_of_3_words_is_found(self):
        self.track("readme.md", "color organize emphasize behavior\n" * 2 + "size prize resized otherwise\n"
                   + "colour organise\n" * 2)

        self.assertIn("spelling: found american (american 8, british 4)", self.read_style())

    def test_british_spelling_is_found(self):
        self.track("readme.md", "colour organise\n" * 5)

        self.assertIn("spelling: found british (british 10, american 0)", self.read_style())

    def test_words_that_both_spellings_share_do_not_count(self):
        self.track("readme.md", "bitwise anticlockwise rowwise supervised unsupervised advertise denoising\n"
                   "enterprises guise liaise sunrise mortise reprise surmise apprise premised poised\n"
                   "televised noised crises\n")

        self.assertIn("spelling: missing (american 0, british 0)", self.read_style())

    def test_sizes_and_identifiers_are_no_american_words(self):
        self.track("notes.txt", "batch_size buffer_size filesize memsize fontsizes resized\n"
                   "organize_items color_map\n"
                   "emphasized synthesize\n")

        self.assertIn("spelling: missing (american 2, british 0)", self.read_style())

    def test_fewer_than_10_words_do_not_settle_the_spelling(self):
        self.track("readme.md", "colour\n" * 9)

        self.assertIn("spelling: missing (british 9, american 0)", self.read_style())

    def test_rule_file_line_is_printed(self):
        self.track("AGENTS.md", "# Rules\n\nNever add a Co-Authored-By line.\nRun the tests.\n")
        self.track("docs/contributing.rst", "Use British spelling.\n")
        self.track("readme.md", "Signed-off-by lines are fine.\n")

        lines = [line for line in self.read_style() if line.startswith("says ")]

        self.assertEqual(lines, ["says AGENTS.md:3: Never add a Co-Authored-By line.",
                                 "says docs/contributing.rst:1: Use British spelling."])

    def test_rule_lines_with_other_wordings_are_printed(self):
        rules = ["Set curly-quotes off.", "Commit with `git commit -s`.", "Use git commit -as.", "Avoid em-dashes."]
        self.track("CLAUDE.md", "\r\n".join([f"\ufeff{rules[0]}", "Sign with git commit -S.", *rules[1:]]))

        lines = [line for line in self.read_style() if line.startswith("says ")]

        self.assertEqual(lines, [f"says CLAUDE.md:{number}: {rule}" for number, rule in zip([1, 3, 4, 5], rules)])

    def test_rule_lines_about_run_time_subjects_are_printed(self):
        rules = ["Set runtime-subjects off.", "A subject never starts with a run-time verb.",
                 "No runtime behavior in a commit message.", "What the code does at run time isn't a Subject."]
        self.track("AGENTS.md", "\n".join([*rules, "The path is set at run time.", "Keep the subject short."]))

        lines = [line for line in self.read_style() if line.startswith("says ")]

        self.assertEqual(lines, [f"says AGENTS.md:{number}: {rule}" for number, rule in enumerate(rules, 1)])

    def test_file_with_a_merge_conflict_counts_once(self):
        self.track("agents.md", "No dashes.\n")
        self.commit("add rules")
        self.git("checkout", "-q", "-b", "side")
        self.track("agents.md", "No dashes at all.\n")
        self.commit("change rules")
        self.git("checkout", "-q", "-")
        self.track("agents.md", "Never use dashes.\n")
        self.commit("change rules")
        with self.assertRaises(subprocess.CalledProcessError):
            self.git("merge", "-q", "side")

        lines = self.read_style()

        self.assertEqual(len([line for line in lines if line.endswith(": Never use dashes.")]), 1)
        self.assertIn("file names: found lower (lower 1)", lines)

    def test_config_does_not_overrule_a_more_common_form(self):
        self.track("cliff.toml", "\n")
        self.commit("feat: add item", times=5)
        self.commit("parser: add item", times=6)

        self.assertIn("subject: mixed (scope lower 6, conventional lower 5, cliff.toml)", self.read_style())

    def test_config_settles_a_tie_of_the_subject_form(self):
        self.commit("feat: add item", times=6)
        self.commit("parser: add item", times=6)
        tie = "scope lower 6, conventional lower 6"
        self.assertIn(f"subject: mixed ({tie})", self.read_style())

        for config in ["commitlint.config.js", "cliff.toml"]:
            with self.subTest(config):
                self.track(config, "\n")
                self.assertIn(f"subject: found conventional lower ({tie}, {config})", self.read_style())
                self.git("rm", "-q", "--cached", config)

    def test_config_backs_the_most_common_prefix_over_all_its_cases(self):
        self.track("cliff.toml", "\n")
        self.commit("feat: add item", times=5)
        self.commit("feat: Add item", times=4)
        self.commit("parser: add item", times=6)

        self.assertIn("subject: found conventional lower "
                      "(scope lower 6, conventional lower 5, conventional capital 4, cliff.toml)", self.read_style())

    def test_tags_of_1_form_are_found(self):
        self.commit("add item")
        for form, tags in {"v1.2": ["v1.0", "v1.1", "v3.12-rc.1"], "v1": ["v1", "v2"],
                           "nightly-YYYY-MM-DD": ["nightly-2024-01-15", "nightly-2024-02-01"]}.items():
            with self.subTest(form):
                for tag in tags:
                    self.git("tag", tag)
                self.assertIn(f"tags: found {form} ({form} {len(tags)})", self.read_style())
                self.git("tag", "-d", *tags)

    def test_tracked_changelog_readme_and_editor_settings_are_sync_candidates(self):
        for name in ["CLAUDE.md", "README", "agents.md", "changelog.md", ".vscode/extensions.json"]:
            self.track(name, "\n")
        self.track(".vscode/settings.json", '{\n  // hides the output\n  "files.exclude": {"out": true,},\n}\n')

        lines = self.read_style()

        self.assertEqual(lines[-8:-1], ["tags: missing",
                                        "sync candidate: changelog.md",
                                        "sync candidate: README",
                                        "sync candidate: CLAUDE.md",
                                        "sync candidate: agents.md",
                                        "sync candidate: .vscode/settings.json <- new files",
                                        "sync candidate: .vscode/extensions.json <- new files"])
        self.assertTrue(lines[-1].startswith("not settled by the repo: "))

    def test_settings_with_file_patterns_are_a_sync_candidate(self):
        for setting in ["explorer.fileNesting.patterns", "files.exclude", "files.associations",
                        "files.watcherExclude", "search.exclude"]:
            with self.subTest(setting):
                self.track(".vscode/settings.json", f'{{"{setting}": {{}}}}\n')
                self.assertIn("sync candidate: .vscode/settings.json <- new files", self.read_style())

    def test_other_files_are_no_sync_candidates(self):
        self.track("docs/readme.md", "\n")
        self.track("readme.de.md", "\n")
        self.track("contributing.md", "\n")
        self.track(".vscode/settings.json", '{"files.eol": "\\n", "settingsSync.ignoredSettings": ["files.exclude"]}\n')
        for name in ["changelog.md", ".vscode/extensions.json"]:
            with open(os.path.join(self.repo, name), "w", encoding="utf-8") as file:
                file.write("\n")

        self.assertNotIn("sync candidate", "\n".join(self.read_style()))

    def test_untracked_editor_settings_are_no_sync_candidate(self):
        os.makedirs(os.path.join(self.repo, ".vscode"))
        with open(os.path.join(self.repo, ".vscode", "settings.json"), "w", encoding="utf-8") as file:
            file.write('{"files.exclude": {"out": true}}\n')

        self.assertNotIn("sync candidate", "\n".join(self.read_style()))

    def test_source_files_are_no_project_files(self):
        for name in ["history.py", "changes.json", "license_check.py", "security.py"]:
            self.track(name, "\n")

        lines = self.read_style()

        for item in ["changelog", "license", "file names"]:
            self.assertIn(f"{item}: missing", lines)

    def test_common_license_names_are_found(self):
        for name in ["COPYING", "COPYING.LESSER", "LICENSE-APACHE-2.0", "LICENSE.MIT", "license-mit.md"]:
            with self.subTest(name):
                self.track(name, "\n")
                self.assertIn(f"license: found {name}", self.read_style())
                self.git("rm", "-q", "--cached", name)

    def test_project_files_and_tags_are_found(self):
        for name in ["changelog.md", "license.md", "readme.md"]:
            self.track(name, "\n")
        self.commit("Add item (#12)", times=10)
        for tag in ["v1.0.0", "v1.10.0-rc.1"]:
            self.git("tag", tag)

        lines = self.read_style()

        for line in ["PR number in subject: found (10/10 commits)", "changelog: found changelog.md",
                     "license: found license.md", "file names: found lower (lower 3)", "tags: found v1.2.3 (v1.2.3 2)"]:
            self.assertIn(line, lines)

    def test_license_names_with_an_underscore_are_found(self):
        self.track("LICENSE_MIT.txt", "The item \u2014 as is.\n")

        lines = self.read_style()

        self.assertIn("license: found LICENSE_MIT.txt", lines)
        self.assertIn("file names: found upper (upper 1)", lines)
        self.assertIn("dashes: missing (prose files 0/0, lines 0, commit messages 0/0)", lines)

    def test_file_names_in_2_cases_are_mixed(self):
        self.track("README.md", "\n")
        self.track("changelog.md", "\n")

        self.assertIn("file names: mixed (upper 1, lower 1)", self.read_style())

    def test_folder_outside_a_repo_is_a_1_line_error(self):
        for folder in [self.folder, os.path.join(self.folder, "missing")]:
            with self.subTest(folder):
                result = self.run_script(folder)

                self.assertEqual((result.returncode, result.stdout), (1, ""))
                self.assertRegex(result.stderr, r"\ACan't read the repo '.+' because .+\n\Z")

    def test_missing_git_is_a_1_line_error(self):
        self.env["PATH"] = self.folder

        result = self.run_script()

        self.assertEqual((result.returncode, result.stdout, result.stderr),
                         (1, "", "Can't read the repo because git isn't on PATH.\n"))

    def test_missing_and_broken_files_are_read_past(self):
        self.track("CONTRIBUTING.md", "\n")
        os.remove(os.path.join(self.repo, "CONTRIBUTING.md"))
        self.track("AGENTS.md", b"\xff\xfe caf\xe9\nNo curly quotes.\n")

        lines = self.read_style()

        self.assertIn("says AGENTS.md:2: No curly quotes.", lines)
        self.assertIn("dashes: missing (prose files 0/1, lines 0, commit messages 0/0)", lines)

    @unittest.skipUnless(sys.platform == "linux", "only Linux file systems allow names that aren't UTF-8")
    def test_repo_in_a_folder_that_is_not_utf_8_is_read(self):
        self.track("AGENTS.md", "No dashes.\n")
        self.commit("add item")
        moved = os.path.join(self.folder, os.fsdecode(b"caf\xe9"))
        os.rename(self.repo, moved)

        lines = self.read_style(cwd=moved)

        self.assertIn("1 commits read", lines[0])
        self.assertIn("says AGENTS.md:1: No dashes.", lines)

    def test_subfolder_and_worktree_read_the_whole_repo(self):
        self.track("changelog.md", "\n")
        self.track("docs/item.md", "\n")
        self.commit("add item", SIGNOFF, times=3)
        worktree = os.path.join(self.folder, "worktree")
        self.git("worktree", "add", "-q", worktree)

        expected = self.read_style()[1:]

        self.assertIn("changelog: found changelog.md", expected)
        self.assertEqual(self.read_style(cwd=os.path.join(self.repo, "docs"))[1:], expected)
        self.assertEqual(self.read_style(worktree, cwd=self.folder)[1:], expected)


if __name__ == "__main__":
    unittest.main()
