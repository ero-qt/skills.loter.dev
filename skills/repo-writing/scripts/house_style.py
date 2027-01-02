"""Prints the style that a repo already has in its commits and files, 1 line for each item.

Usage:
    python house_style.py [repo]    the repo of the current folder by default

An item is `found` with its value, `mixed` or `missing`, with the counts behind it. Spelling is found `american` or
`british`. The other 5 knobs are only ever found `on`, because a history that never uses something doesn't prove that it
is banned. A `says` line quotes a rule file, and that rule beats the counts. A `sync candidate` line suggests a line for
`.git/work-loop/sync`, the list of what has to stay in sync with a commit. The last line lists the knobs that the repo
doesn't settle.
"""

import collections
import os
import re
import subprocess
import sys

import prose_check

# Only the newest commits count, because a repo changes its style over time.
SAMPLE = 50
# The sample is picked from this many commits because reading a whole long history is slow.
SEARCHED = 1000
# Fewer commits or words than this don't show a form.
ENOUGH = 10
MAJORITY = 2 / 3
IN_USE = 0.2
IN_USE_LINES = 5
NEWEST_TAGS = 20

Commit = collections.namedtuple("Commit", "author subject body trailers signoffs")
COMMIT_FORMAT = "%an %ae%x00%s%x00%b%x00%(trailers:only)%x00%(trailers:key=Signed-off-by)"
BOT = re.compile(r"\bbot\b", re.I)
SKIPPED = re.compile(prose_check.AUTOSQUASH.pattern + r"|revert\b|v?\d+(\.\d+)+\S*$", re.I)
PULL_REQUEST = re.compile(r"\(#\d+\)$")

PROSE_FILES = prose_check.PROSE_FILES + (".adoc",)
PROSE_ENDING = f"({'|'.join(map(re.escape, PROSE_FILES))})?$"
VENDORED = re.compile(r"(^|/)(vendor(ed)?|third[-_]?party|node_modules)/", re.I)
TOOL_FILE = re.compile(r"(cmakelists|robots|.*(requirements|constraints).*)\.txt$", re.I)
AGENTS_FILE = re.compile("(agents|claude)" + PROSE_ENDING, re.I)
CONTRIBUTING = re.compile(r"(\.github/|docs/)?contributing" + PROSE_ENDING, re.I)
RULE_FILE = re.compile(AGENTS_FILE.pattern + "|" + CONTRIBUTING.pattern, re.I)
DCO = re.compile(r"\bDCO\b|developer certificate of origin", re.I)
NEGATION = re.compile(r"\b(no|not|never|without|optional)\b|n\Wt\b", re.I)
KNOB_MENTION = re.compile(
    r"co-authored-by|\btrailers?\b|generated[- ]with|\battribution\b|\bsign(ed)?[- ]?offs?\b|"
    r"commit (?-i:-\w*s)|\bdash(es)?\b|\b(curly|smart|straight|typographic)[- ]quot|"
    r"\b(british|american)\b|\bspelling\b|\bruntime-subjects\b|"
    r"^(?=.*\b(subjects?|commit[- ]messages?)\b).*\brun[- ]?time\b|" + DCO.pattern, re.I)
# Matches names like "COPYING.LESSER" and "LICENSE-APACHE-2.0" too, but no source file.
LICENSE = re.compile(r"(licen[cs]e|copying|unlicense)([-_][\w-]+(\.\d+)*|(?-i:\.[A-Z]+))?" + PROSE_ENDING, re.I)
CHANGELOG = re.compile(r"(changelog|changes|history)" + PROSE_ENDING, re.I)
README = re.compile("readme" + PROSE_ENDING, re.I)
PROJECT_FILE = re.compile(r"(readme|changelog|licen[cs]e|contributing|agents|security)([-_][\w-]+)?" + PROSE_ENDING,
                          re.I)
SUBJECT_CONFIG = re.compile(r"(\.commitlintrc(\.\w+)?|commitlint\.config\.\w+|\.czrc|\.?cz\.\w+|\.?cliff\.toml)$")

EDITOR_SETTINGS = ".vscode/settings.json"
EDITOR_EXTENSIONS = ".vscode/extensions.json"
# Matches the settings that have patterns for file names, because a new file can need a new pattern.
FILE_PATTERN_SETTING = re.compile(
    r'"(explorer\.fileNesting\.patterns|files\.(exclude|associations|watcherExclude)|search\.exclude)"\s*:')


def run_git(repo, *args):
    # Keeps the bytes of a path that isn't UTF-8, because the path wouldn't open without them.
    try:
        return subprocess.run(["git", "-C", repo, *args], capture_output=True, encoding="utf-8",
                              errors="surrogateescape")
    except FileNotFoundError:
        sys.exit("Can't read the repo because git isn't on PATH.")


def read_commits(root):
    """Returns the sample, newest first."""
    log = run_git(root, "log", "-z", f"-{SEARCHED}", "--no-merges", "--no-show-signature", "--encoding=UTF-8",
                  f"--format={COMMIT_FORMAT}")
    fields = iter(log.stdout.split("\0"))
    commits = map(Commit._make, zip(*[fields] * len(Commit._fields)))
    return [commit for commit in commits
            if not BOT.search(commit.author) and not SKIPPED.match(commit.subject)][:SAMPLE]


def read_lines(root, name):
    """Returns the lines of a tracked file, or an empty list when the file can't be read."""
    try:
        with open(os.path.join(root, name), encoding="utf-8-sig", errors="replace") as file:
            return [line.strip() for line in file]
    except OSError:
        return []


def read_prose(root, names):
    """Returns the lines of each prose file without its code and without the license texts."""
    texts = []
    for name in names:
        base = os.path.basename(name)
        if name.lower().endswith(PROSE_FILES) and not LICENSE.match(base) and not TOOL_FILE.match(base):
            fence = prose_check.Fence()
            lines = [prose_check.strip_code(line) for line in read_lines(root, name) if not fence.skip(line)]
            if lines:
                texts.append(lines)
    return texts


def count_marked(knob, lines):
    """Counts the lines that a rule of the knob flags."""
    patterns = [pattern for rule, pattern in prose_check.HARD if prose_check.PICKED[rule][0] == knob]
    return sum(any(pattern.search(line) for pattern in patterns) for line in lines)


def count_forms(forms):
    return ", ".join(f"{form} {count}" for form, count in forms.most_common(3))


def seen_state(seen, in_use):
    return "found" if in_use else "mixed" if seen else "missing"


def majority(forms):
    """Returns the state and the form that most of the counted things have."""
    total = sum(forms.values())
    if total < ENOUGH:
        return "missing", ""
    form, count = forms.most_common(1)[0]
    return ("found", form) if count >= MAJORITY * total else ("mixed", "")


def only_form(forms):
    """Returns the state and the form when every counted thing has the same form."""
    return ("found", *forms) if len(forms) == 1 else (seen_state(forms, False), "")


def has_trailer(commit):
    """Returns whether a commit has a Co-Authored-By trailer or a generated-with line, which git doesn't parse."""
    text = [line for line in commit.body.splitlines() if not line.lower().lstrip().startswith("co-authored-by:")]
    return count_marked("trailers", commit.trailers.splitlines() + text) > 0


def find_trailers(commits):
    used = sum(map(has_trailer, commits))
    state = seen_state(used, used and used >= IN_USE * len(commits))
    return state, "on", f"Co-Authored-By or generated-with in {used}/{len(commits)} commits"


def find_signoff(commits, root, names):
    signed = sum(bool(commit.signoffs) for commit in commits)
    rules = [name for name in names if name.lower() == ".github/dco.yml" or CONTRIBUTING.match(name)
             and any(DCO.search(line) and not NEGATION.search(line) for line in read_lines(root, name))]
    state = seen_state(signed, rules or signed and signed >= MAJORITY * len(commits))
    return state, "on", ", ".join([f"Signed-off-by in {signed}/{len(commits)} commits", *rules])


def find_mark(knob, commits, texts):
    counts = [count for count in (count_marked(knob, lines) for lines in texts) if count]
    messages = sum(count_marked(knob, [commit.subject, *commit.body.splitlines()]) > 0 for commit in commits)
    in_use = sum(counts) >= IN_USE_LINES and len(counts) >= IN_USE * len(texts)
    return (seen_state(counts or messages, in_use), "on",
            f"prose files {len(counts)}/{len(texts)}, lines {sum(counts)}, commit messages {messages}/{len(commits)}")


def find_spelling(texts):
    words = collections.Counter()
    for line in (line for lines in texts for line in lines):
        words["american"] += sum(1 for _ in prose_check.AMERICAN.finditer(line))
        words["british"] += sum(prose_check.is_british(match[0]) for match in prose_check.BRITISH.finditer(line))
    return *majority(words), count_forms(words)


def find_run_time_subjects(commits):
    used = sum(prose_check.starts_with_run_time_verb(commit.subject) for commit in commits)
    state = seen_state(used, used and used >= IN_USE * len(commits))
    return state, "on", f"run-time verb first in {used}/{len(commits)} commits"


def subject_form(subject):
    conventional = prose_check.CONVENTIONAL.match(subject)
    prefix = prose_check.find_prefix(subject)
    first = subject[prefix.end() if prefix else 0:][:1]
    case = "lower" if first.islower() else "capital" if first.isupper() else "other"
    return f"{'conventional' if conventional else 'scope' if prefix else 'plain'} {case}"


def find_subject(commits, names):
    forms = collections.Counter(subject_form(commit.subject) for commit in commits)
    configs = [name for name in names if SUBJECT_CONFIG.match(name)]
    state, form = majority(forms)
    prefixes = collections.Counter(subject_form(commit.subject).split()[0] for commit in commits)
    if state == "mixed" and configs and prefixes["conventional"] == max(prefixes.values()):
        state, form = "found", next(form for form, _ in forms.most_common() if form.startswith("conventional"))
    return state, form, ", ".join(filter(None, [count_forms(forms), *configs]))


def has_body(commit):
    """Returns whether a message has text besides its trailers, a generated-with and a cherry-pick line."""
    trailers = {line.strip() for line in commit.trailers.splitlines()}
    lines = [line.strip() for line in commit.body.splitlines()]
    return any(line and line not in trailers and not line.startswith("(cherry picked from commit ")
               and not count_marked("trailers", [line]) for line in lines)


def find_body(commits):
    forms = collections.Counter("body" if has_body(commit) else "subject only" for commit in commits)
    return *majority(forms), f"body in {forms['body']}/{len(commits)} commits"


def find_pull_request(commits):
    count = sum(bool(PULL_REQUEST.search(commit.subject)) for commit in commits)
    return seen_state(count, count and count >= MAJORITY * len(commits)), "", f"{count}/{len(commits)} commits"


def list_root_files(pattern, names):
    return [name for name in names if "/" not in name and pattern.match(name)]


def find_files(pattern, names):
    files = list_root_files(pattern, names)
    return seen_state(files, files), ", ".join(files), ""


def find_name_case(names):
    stems = [name.split(".")[0] for name in names if "/" not in name and PROJECT_FILE.match(name)]
    cases = collections.Counter("lower" if stem.islower() else "upper" if stem.isupper() else "capital"
                                for stem in stems)
    return *only_form(cases), count_forms(cases)


def tag_form(tag):
    """Returns a tag with its date or its version replaced by a pattern like `YYYY-MM-DD` or `1.2.3`."""
    dated = re.sub(r"(19|20)\d\d(-?)\d\d\2\d\d(?!\d)", r"YYYY\2MM\2DD", tag)
    return re.sub(r"(\d+(\.\d+)+|\d+$).*",
                  lambda version: ".".join(map(str, range(1, version[1].count(".") + 2))), dated)


def find_tags(root):
    tags = run_git(root, "for-each-ref", "--sort=-creatordate", f"--count={NEWEST_TAGS}",
                   "--format=%(refname:strip=2)", "refs/tags").stdout.splitlines()
    forms = collections.Counter(map(tag_form, tags))
    return *only_form(forms), count_forms(forms)


def find_sync_candidates(root, names):
    """Returns the lines that a repo can use in `.git/work-loop/sync`."""
    docs = [name for pattern in (CHANGELOG, README, AGENTS_FILE) for name in list_root_files(pattern, names)]
    editor_files = []
    if EDITOR_SETTINGS in names and any(map(FILE_PATTERN_SETTING.search, read_lines(root, EDITOR_SETTINGS))):
        editor_files.append(EDITOR_SETTINGS)
    if EDITOR_EXTENSIONS in names:
        editor_files.append(EDITOR_EXTENSIONS)
    return docs + [f"{name} <- new files" for name in editor_files]


def describe(item, state, value, evidence):
    value = f" {value}" if value and state == "found" else ""
    return f"{item}: {state}{value}" + (f" ({evidence})" if evidence else "")


def main(args):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    repo = args[0] if args else "."
    top = run_git(repo, "rev-parse", "--show-toplevel")
    if top.returncode:
        sys.exit(f"Can't read the repo '{repo}' because git failed: {top.stderr.splitlines()[0]}")
    root = top.stdout.rstrip("\r\n")
    # Git prints a file with a merge conflict once for each side.
    names = [name for name in dict.fromkeys(run_git(root, "ls-files", "-z").stdout.split("\0")[:-1])
             if not VENDORED.search(name)]
    commits = read_commits(root)
    texts = read_prose(root, names)

    knobs = {
        "trailers": find_trailers(commits),
        "signoff": find_signoff(commits, root, names),
        "dashes": find_mark("dashes", commits, texts),
        "curly-quotes": find_mark("curly-quotes", commits, texts),
        "spelling": find_spelling(texts),
        "runtime-subjects": find_run_time_subjects(commits),
    }
    brief = {
        "subject": find_subject(commits, names),
        "body": find_body(commits),
        "PR number in subject": find_pull_request(commits),
        "changelog": find_files(CHANGELOG, names),
        "license": find_files(LICENSE, names),
        "file names": find_name_case(names),
        "tags": find_tags(root),
    }

    print(f"{root}: {len(commits)} commits read")
    for name in names:
        if RULE_FILE.match(os.path.basename(name)):
            for number, line in enumerate(read_lines(root, name), 1):
                if KNOB_MENTION.search(line):
                    print(f"says {name}:{number}: {line}")
    for item, result in {**knobs, **brief}.items():
        print(describe(item, *result))
    for candidate in find_sync_candidates(root, names):
        print(f"sync candidate: {candidate}")
    print("not settled by the repo:", ", ".join(knob for knob in knobs if knobs[knob][0] != "found") or "nothing")


if __name__ == "__main__":
    main(sys.argv[1:])
