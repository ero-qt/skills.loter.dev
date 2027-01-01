"""Flags tells in repo prose: drafts, commit subjects and the comments in a staged diff.

Usage:
    python prose_check.py draft.md [more files]   check whole files
    python prose_check.py --text "add tick provider"
    python prose_check.py --staged                check added lines of the staged diff
    python prose_check.py < draft.md              check stdin
    python prose_check.py --explain "triad"       print why a rule flags and the fix

Each finding prints as `where:line: kind: rule: excerpt`. A `hard` finding makes the
exit code 1. A `check` finding needs a human look, since a regex can't tell a verb
from a noun or a real list from a comma chain. A `warn` finding needs the same look and
counts as `to check`, but the commit guard shows it too.

A NUL byte is always a hard finding. The rules for dashes, curly quotes, trailers and
sign-offs (hard), for British spelling (check) and for a run-time verb at the start of
a commit subject (warn, only the 1st line of `--text` that isn't blank) only run when
the user picked them with a knob, and their findings end with that knob. The knobs come
from `work-loop/knobs.json` in the git folder of the current repo, then from
`knobs.json` in the folder of the CLAUDE_PLUGIN_DATA environment variable, or of
LOTER_DATA without it.

Then Vale runs the rules in `../vale` on the same lines when it's on PATH or at the
path in the VALE environment variable. Its alerts print as `check` findings named
`Tells.<Rule>`. When Vale is missing or fails, the script prints only the `hard` and
`warn` findings, then the reason on stderr, and exits with 2. A run with no text to check
prints `0 hard, 0 to check` and exits with 0 without looking for Vale.

A 2nd pass reads whole paragraphs and the whole text for rhythm: sentence lengths,
openers, a verb used over and over. Every file and stdin also get a line like
`draft.md: tells: 7 in 310 words, 2.3 per 100`. Read a text again when it's above
1 per 100. The flags follow the habits of today's models and change with them, so
a clean run proves nothing. A person still reads anything longer than a subject.
"""

import dataclasses
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HARD = [
    ("em or en dash", re.compile(r"[—–]")),
    ("double hyphen used as a dash", re.compile(r"\w -- \w")),
    ("trailer", re.compile(r"^\s*co-authored-by:|generated with \[?claude|\U0001F916", re.I)),
    ("sign-off", re.compile(r"^\s*signed-off-by:", re.I)),
    ("curly quote", re.compile(r"[“”‘’]")),
]

RUN_TIME_SUBJECT = "subject with a run-time verb"

# The knob of each rule that the user picks, with the value that turns the rule on and the value that turns it off.
PICKED = {
    "em or en dash": ("dashes", "off", "on"),
    "double hyphen used as a dash": ("dashes", "off", "on"),
    "trailer": ("trailers", "off", "on"),
    "sign-off": ("signoff", "off", "on"),
    "curly quote": ("curly-quotes", "off", "on"),
    "British spelling": ("spelling", "american", "british"),
    RUN_TIME_SUBJECT: ("runtime-subjects", "off", "on"),
}

AUTOSQUASH = re.compile(r"(fixup|squash|amend)! ")
CONVENTIONAL = re.compile(r"^(build|chore|ci|docs|feat|fix|perf|refactor|revert|style|test)(\([^)]+\))?!?: ")
SCOPE = re.compile(r"[\w./*{}()!-]+(, ?[\w./*{}()!-]+)*: ")
# Leaves out verbs that also describe a change to the repo, like "use", "keep", "enable" or "require".
RUN_TIME_VERB = re.compile(
    r"(make|allow|disallow|forbid|let|ensure|resolve|skip|handle|support|prevent|avoid|return|detect|respect|honou?r|"
    r"accept|reject|validate|warn|treat|fail|retry|throw|raise|don['\u2019]t)(?!\S)", re.I)


def spelling_pattern(stems, ending, shared):
    """Matches the words of 1 spelling, without the words that match `shared` and without identifiers."""
    return re.compile(rf"\b({stems})[^\W_]*\b|\b(?!{shared})[^\W_]+{ending}(e|ed|es|ing|ation)\b", re.I)


BRITISH_STEMS = "favour|colour|behaviour|honour|neighbour|centre"
BRITISH = spelling_pattern(BRITISH_STEMS, "is", r"\w*wise\b")
# "filesize" and "resize" are the same in both spellings, "emphasize" and "synthesize" aren't.
AMERICAN = spelling_pattern(BRITISH_STEMS.replace("our", "or").replace("tre", "ter"), "iz",
                            r"\w*(?<!pha|nta|sta|the)siz|priz|seiz|maiz")

CHECK = [
    ("'name' as a verb", re.compile(r"\b(names|named|naming)\b|\bname (the|a|an|its|one|each|every|both|them|it)\b", re.I)),
    ("'says' for code or output", re.compile(r"\b(says|saying)\b|\bsays so\b", re.I)),
    ("clipped negation", re.compile(
        r"\b(has|have|had|finds?|found|returns?|allocates?) (no|nothing)\b|\bno other\b", re.I)),
    ("'lands'", re.compile(r"\b(lands?|landed|landing)\b", re.I)),
    ("'hold' or 'held'", re.compile(r"\b(hold|holds|held|holding)\b", re.I)),
    ("'carry'", re.compile(r"\b(carry|carries|carried|carrying)\b", re.I)),
    ("'told by' or 'stands on'", re.compile(r"\btold by\b|\bstands? on\b", re.I)),
    ("jargon or sales word", re.compile(
        r"\b(gap|corpus|afresh|flavou?r|watchdog|seamless(ly)?|robust|comprehensive|crucial|pivotal|"
        r"delve|leverag(e|es|ed|ing)|utili[sz](e|es|ed|ing)|vendored|era|lineage)\b", re.I)),
    ("filler word", re.compile(r"\b(simply|easily|basically|actually|obviously)\b", re.I)),
    ("praise for the reviewer", re.compile(r"\bgood catch\b|\bgreat (point|catch|question)\b", re.I)),
    ("validation", re.compile(r"\byou'?re (absolutely )?right\b", re.I)),
    ("framing phrase", re.compile(
        r"\bnote that\b|\bworth (noting|mentioning)\b|\bit'?s worth\b|\bone trap\b|\bnext up\b|"
        r"\bcoming soon\b|\btests? cover\b|\blet'?s dive\b|\bhere'?s the thing\b|\bimportantly\b|"
        r"\bin summary\b|\bto summari[sz]e\b|\bit'?s important to\b", re.I)),
    ("copula dodge", re.compile(r"\b(serves?|served|acts?|acted|functions?) as (a|an|the)\b|\bboasts?\b", re.I)),
    ("participle tail", re.compile(
        r", (ensuring|allowing|enabling|making|highlighting|reflecting|providing|leaving)\b", re.I)),
    ("contrast frame", re.compile(
        r"\bnot (just|only|merely) [^.]{1,60}\bbut\b|\b(isn'?t|is not|aren'?t|wasn'?t)\b[^.]{1,60}, "
        r"(it'?s|it is|they'?re)\b|\brather than\b", re.I)),
    # 3 lowercase words that end the clause, because a list of names like "Linux, Mac and Windows" or of
    # longer items like "the config, the cache and the log" is a real list.
    ("triad", re.compile(r"\b[a-z]+, [a-z]+,? (and|or) [a-z]+(?=[.,;:!?)]|$)")),
    ("fronted clause", re.compile(
        r"(^|[.!?] )\s*([-*] )?(Because|Since|While|Although|Given|With|By \w+ing)\b|(^|[.!?] )``,? is an?\b")),
    ("colon setup", re.compile(
        r"^(?!(Usage|Note|Example|Examples|Title|Body|Before|After|Bad|Good|Rejected|Written instead|Fix|Tip|"
        r"Warning|Important|Default|Output|Input|Source|Sources):)[A-Z][^.:`]{3,40}: [a-z]")),
    ("nominalization", re.compile(
        r"\b(perform|provide|make|do|give|offer)(s|ed|ing)? (a |an |the )?\w+(tion|ment|ance|ence|sion)\b|"
        r"\bprovides? support for\b", re.I)),
    ("formal connective", re.compile(
        r"(^|[.!?] )\s*([-*] )?(Moreover|Additionally|Furthermore|Consequently|Notably|Thus|Hence)\b")),
    ("significance claim", re.compile(
        r"\bplays? an? (key|important|crucial|vital|central|major) role\b|\bpain points?\b|"
        r"\bcommon (source of|pitfall)\b", re.I)),
    ("announcing intro", re.compile(
        r"\bthere are \d+ (things|steps|parts|ways|reasons)\b|"
        r"\bthis (section|document|page|guide|PR|change) (covers|describes|explains|walks)\b", re.I)),
    ("teaching tone", re.compile(r"\bplease (ensure|make sure|note|remember)\b|\bensure that\b", re.I)),
    ("'here' for the user's machine", re.compile(
        r"\b(run|runs|ran|installed|works?|worked|built|build|test(ed)?) (it |them )?here\b|\bthis machine\b", re.I)),
    ("history word", re.compile(r"\b(previously|used to|no longer|anymore)\b", re.I)),
    # A list keeps its ", and" before the last item. Only a 2nd clause with its own subject and verb counts.
    ("clause after ', and'", re.compile(
        r", and (?:(?:that|it|there|here|he|she)'s|(?:they|we|you)'re|"
        r"(?:(?:the|a|an|this|that|these|those|its|their|our|my|your|each|every|another|no|all|both|some) (?:(?!(?:of|in|for|per|on|from|to|with|by|and|or) )[\w'-]+ ){1,4}?|"
        r"(?:it|they|we|i|you|he|she|that|this|there|nothing|everything|nobody) |"
        r"(?:``|#\d+|[A-Z][\w.]*)(?:'s)? (?:[a-z-]+ ){0,2}?)"
        r"(?:is|are|was|were|has|have|had|does|do|did|can|could|will|would|should|must|may|might|"
        r"isn't|aren't|wasn't|doesn't|don't|didn't|can't|won't|"
        r"(?:get|keep|read|write|run|need|take|make|return|stop|start|use|add|show|wait|count|clear|check|come|work|"
        r"break|change|find|give|call|set|put|send|load|build|throw|fail|print|skip|open|close|pick|drop|stay|turn)s|"
        r"goes|went|got|kept|wrote|ran|took|made|came|broke|found|gave|sent|built|threw|passes|fixes|"
        r"(?:fix|fail|pass|add|skip|pick|open|close|start|stop|need|show|wait|count|clear|check|work|print|call|load|"
        r"return|chang|us|mov|merg|drop)(?:ed|d|ped))\b)", re.I)),
    ("'one' as a pronoun", re.compile(
        r"\b(?:the|this|that|which|each|another|with|a|an)(?: [a-z-]+)? ones?"
        r"(?=[.,;:!?)]|$| (?:that|which|who|with|in|on|for|from|is|are|was|were|has|have|and|or|but)\b)", re.I)),
    ("semicolon in prose", re.compile(r"\w; [A-Za-z]")),
    ("spelled-out number", re.compile(
        r"\b(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|twenty|thirty|forty|fifty|hundred)\b", re.I)),
    ("British spelling", BRITISH),
    # Skips greetings like "Hey!" and "Thanks!", which the user writes on purpose.
    ("exclamation mark", re.compile(r"\w(?<!\bhey)(?<!\bhi)(?<!\bthanks)(?<!\bthank you)!(\s|$)", re.I)),
    ("spaced hyphen used as a dash", re.compile(r"\w - \w")),
]

# Rules for code comments only, because people do know and want things in prose.
COMMENT_ONLY = [
    ("code that talks or thinks", re.compile(r"\b(tells?|asks?|answers?|knows?|wants?|decides?)\b", re.I)),
    ("'now' in a comment", re.compile(r"\bnow\b", re.I)),
]

MARKDOWN = [
    ("heading bigger than h3", re.compile(r"^#{1,2} ")),
    ("Title Case heading", re.compile(r"^#+\s+([A-Z][\w'-]*\s+){2,}[A-Z]")),
    ("bold label bullet", re.compile(r"^\s*[-*] \*\*[^*]+:\*\*")),
]

TABLE_CELL_WORDS = 25

# Words with -ise in both spellings, without "un" and in their base form.
NOT_BRITISH = {"advertise", "advise", "anise", "appraise", "apprise", "arise", "braise", "bruise", "chastise",
               "circumcise", "comprise", "compromise", "concise", "crises", "cruise", "demise", "denoise", "despise",
               "devise", "disguise", "enterprise", "excise", "exercise", "expertise", "franchise", "guise",
               "imprecise", "improvisation", "improvise", "incise", "liaise", "malaise", "mayonnaise", "merchandise",
               "moonrise", "mortise", "noise", "paradise", "poise", "porpoise", "praise", "precise", "premise",
               "promise", "raise", "reappraise", "reprise", "revise", "rise", "sunrise", "supervise", "surmise",
               "surprise", "televise", "tortoise", "treatise", "turquoise", "uprise", "valise"}

# Files that quote bad examples on purpose. They only get the hard rules, since every other rule
# would flag the examples.
QUOTES_BAD_EXAMPLES = ("SKILL.md", "tells.md")
TELLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "references", "tells.md")
VALE_CONFIG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "vale", ".vale.ini")
# Well under the 30 seconds after which the commit guard stops the script.
VALE_TIMEOUT = 15
# Vale rules with a twin among the rules of the script. Only the script's finding prints.
TWINS = {
    "Tells.ClippedNegation": "clipped negation",
    "Tells.CommaAndClause": "clause after ', and'",
    "Tells.ThingSpeaks": "'says' for code or output",
}

# Verbs a draft tends to use for every sentence about contents. Each group counts as 1 verb.
FLAT_VERBS = {
    "has": ("has", "have"), "contains": ("contains", "contain"), "holds": ("holds", "hold"),
    "keeps": ("keeps", "keep"), "lists": ("lists",), "shows": ("shows",), "provides": ("provides", "provide"),
    "includes": ("includes", "include"), "offers": ("offers", "offer"), "uses": ("uses",), "gives": ("gives",),
    "makes": ("makes",),
}
HEDGES = re.compile(r"\b(may|might|could(?! not)|potentially|possibly|perhaps|somewhat|arguably|likely|probably|"
                    r"generally|typically|in some (cases|setups|situations)|tends? to)\b", re.I)
REASONS = re.compile(r"\b(because|since|so|which)\b", re.I)
CLOSERS = re.compile(r"^(This|That|Overall|In short|Ultimately)\b")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9`\"(\[])")

SLASH = re.compile(r"(?<![:\"'])(?://[/!]?|/\*+|^\s*\*(?!/))\s?(.*)$")
HASH = re.compile(r"(?<![\w\"'])#(?![\[!])\s?(.*)$")
DASHES = re.compile(r"(?<![\w-])--\s?(.*)$")
ANGLE = re.compile(r"<!--\s?(.*?)(-->|$)")
COMMENTS = {
    SLASH: (".rs", ".cs", ".js", ".jsx", ".ts", ".tsx", ".c", ".h", ".cc", ".cpp", ".hpp", ".java", ".kt",
            ".go", ".swift", ".scala", ".dart", ".zig"),
    HASH: (".py", ".sh", ".bash", ".ps1", ".psm1", ".toml", ".yml", ".yaml", ".rb", ".cfg", ".ini", ".conf",
           ".editorconfig", ".gitignore", ".gitattributes", "Dockerfile", "Makefile"),
    DASHES: (".sql", ".lua", ".hs"),
    ANGLE: (".xml", ".html", ".htm", ".csproj", ".props", ".targets", ".xaml", ".slnx", ".svg"),
}
PROSE_FILES = (".md", ".markdown", ".txt", ".rst")


def read_knob_files():
    """Returns the content of the repo's knobs file and of the user's, without a file that is missing or broken."""
    folders = []
    try:
        git = subprocess.run(["git", "rev-parse", "--git-common-dir"], capture_output=True, text=True,
                             encoding="utf-8", errors="replace")
        if git.returncode == 0:
            folders.append(os.path.join(git.stdout.rstrip("\r\n"), "work-loop"))
    except OSError:
        # Without git only the user's file counts.
        pass
    data_folder = os.environ.get("CLAUDE_PLUGIN_DATA") or os.environ.get("LOTER_DATA")
    if data_folder:
        folders.append(data_folder)

    files = []
    for folder in folders:
        try:
            with open(os.path.join(folder, "knobs.json"), encoding="utf-8", errors="replace") as file:
                knobs = json.load(file)
        except (OSError, ValueError, RecursionError):
            continue
        if isinstance(knobs, dict):
            files.append(knobs)
    return files


def is_on(rule, knob_files):
    """Returns whether a rule runs. The first file with a value that the knob takes decides for a rule in PICKED."""
    if rule not in PICKED:
        return True
    knob, on, off = PICKED[rule]
    values = [" ".join(str(knobs.get(knob)).split()).lower() for knobs in knob_files]
    return next((value for value in values if value in (on, off)), off) == on


def comment_text(path, line):
    """Returns the comment part of a code line, or None when the line doesn't have a comment."""
    for pattern, endings in COMMENTS.items():
        if path.endswith(endings):
            match = pattern.search(line)
            return match.group(1).strip() if match else None
    return None


def strip_code(line):
    """Removes inline code spans and URLs, which hold names the rules must not judge."""
    line = re.sub(r"`[^`]*`", "``", line)
    return re.sub(r"https?://\S+", "", line)


def is_british(word):
    """Returns whether a match of the British pattern isn't a word like "raised", which both spellings share."""
    base = re.sub(r"is(ed|es|ing)$", "ise", word.lower().removeprefix("un"))
    return not {word.lower(), base} & NOT_BRITISH


def check_line(where, number, text, markdown, findings, comment=False, staged=False):
    prose = strip_code(text)
    for rule, pattern in HARD:
        if pattern.search(prose):
            findings.append((where, number, "hard", rule, text.strip()))
    if quotes_bad_examples(where):
        return
    # Heading sizes only matter in PR, issue and comment bodies, not in files with their own heading format.
    if markdown and not base_name(where).upper().startswith(("README", "CHANGELOG")):
        for rule, pattern in MARKDOWN:
            if pattern.search(text) and not (staged and rule == "heading bigger than h3"):
                findings.append((where, number, "check", rule, text.strip()))
    if markdown and long_table_cell(prose):
        findings.append((where, number, "check", "long table cell", text.strip()))
    for rule, pattern in CHECK + (COMMENT_ONLY if comment else []):
        matches = [match.group(0).lower() for match in pattern.finditer(prose)]
        if rule == "British spelling":
            matches = [word for word in matches if is_british(word)]
        if matches:
            findings.append((where, number, "check", rule, text.strip()))


def find_prefix(subject):
    """Returns the match of a conventional or scope prefix like `feat(parser): ` or `parser: `, or None."""
    return CONVENTIONAL.match(subject) or SCOPE.match(subject)


def starts_with_run_time_verb(subject):
    """Returns whether the first word after the prefix is a run-time verb.

    An autosquash subject never counts, because it has to match the subject of its target.
    """
    prefix = find_prefix(subject)
    return not AUTOSQUASH.match(subject) and bool(RUN_TIME_VERB.match(subject, prefix.end() if prefix else 0))


def check_subject(text, findings):
    """Flags a commit subject whose first word is a verb for what the code does at run time."""
    # git drops the blank lines at the start of a message
    number, subject = next(((number, line.strip()) for number, line in enumerate(text.splitlines(), 1)
                            if line.strip()), (1, ""))
    if starts_with_run_time_verb(subject):
        findings.append(("<text>", number, "warn", RUN_TIME_SUBJECT, subject))


def long_table_cell(prose):
    """Returns whether a markdown table row has a cell with more words than a reader takes in at a glance."""
    if not prose.lstrip().startswith("|"):
        return False
    cells = re.split(r"(?<!\\)\|", prose.strip().strip("|"))
    return any(len(words(cell)) > TABLE_CELL_WORDS for cell in cells)


class Fence:
    """Tracks code fences, so a 3-backtick fence inside a 4-backtick one doesn't end it.

    A fence of 4 or more backticks with no language, `markdown` or `md` is a draft wrapper around a PR or issue
    body, so the prose inside it is checked and only the code fences inside it are skipped.
    """

    def __init__(self):
        self.open = None
        self.wrapper = None

    def skip(self, line):
        """Returns whether the line is a fence or sits inside a code fence."""
        mark = re.match(r"\s*(`{3,}|~{3,})(.*)$", line)
        if self.open is None:
            if not mark:
                return False
            ticks, info = mark.group(1), mark.group(2).strip()
            if self.wrapper and ticks[0] == self.wrapper[0] and len(ticks) >= len(self.wrapper) and not info:
                self.wrapper = None
            elif self.wrapper is None and ticks[0] == "`" and len(ticks) >= 4 and info in ("", "markdown", "md"):
                self.wrapper = ticks
            else:
                self.open = ticks
            return True
        if mark and mark.group(1)[0] == self.open[0] and len(mark.group(1)) >= len(self.open) and not mark.group(2).strip():
            self.open = None
        return True


def words(text):
    """Returns the words of a line that went through strip_code, with each code span as 1 word."""
    return re.findall(r"``|[\w'-]*\w", text)


def paragraphs(lines):
    """Splits (number, line) pairs into paragraphs. A list item is a paragraph of its own.

    Headings, table rows, quotes and HTML comments end a paragraph and aren't part of any.
    """
    block = []
    for number, line in lines:
        item = re.match(r"\s*(?:[-*+]|\d+[.)]) (.*)$", line)
        if item or not line.strip() or re.match(r"\s*(#|\||>|<!--)", line):
            if block:
                yield block
            block = [(number, item.group(1))] if item else []
            continue
        block.append((number, line))
    if block:
        yield block


def sentences(block):
    """Returns (number, sentence) pairs for a paragraph, joining a sentence that wraps onto the next line."""
    found, current = [], None
    for number, line in block:
        for piece in SENTENCE_END.split(strip_code(line).strip()):
            if not piece:
                continue
            current = (current[0], current[1] + " " + piece) if current else (number, piece)
            if re.search(r"[.!?][\"')\]]*$", piece):
                found.append(current)
                current = None
    if current:
        found.append(current)
    return found


def check_paragraphs(where, lines, findings, report=None):
    """Checks the rhythm of each paragraph. Only findings on a line in `report` count, when it's given."""
    def add(numbers, rule, excerpt):
        number = next((number for number in numbers if report is None or number in report), None)
        if number is not None:
            findings.append((where, number, "check", rule, excerpt.strip()))
        return number is not None

    for block in paragraphs(lines):
        found = sentences(block)
        counts = [len(words(sentence)) for _, sentence in found]
        # A run of sentences with the same skeleton gets 1 finding, not 1 for each sentence after the 2nd.
        in_run = False
        for index, (number, sentence) in enumerate(found):
            if counts[index] >= 28 and len(REASONS.findall(sentence)) >= 2:
                add([number], "decision packed into 1 sentence", sentence)
            if sum(1 for _ in HEDGES.finditer(sentence)) >= 2:
                add([number], "hedge stack", sentence)
            if index >= 2:
                three = found[index - 2:index + 1]
                # Every code span turns into ``, so code span openers don't count as the same first word.
                openers = {words(text)[0].lower() for _, text in three if words(text)}
                same = (len(openers) == 1 and openers != {"``"}) or all(", and " in text for _, text in three)
                if not same:
                    in_run = False
                elif not in_run:
                    in_run = add([line for line, _ in three], "same skeleton in a row", sentence)
        if len(found) >= 2 and CLOSERS.match(found[-1][1]):
            add([found[-1][0]], "closing restatement", found[-1][1])
        if len(found) >= 4 and max(counts) - min(counts) < 0.25 * sum(counts) / len(counts):
            add([number for number, _ in found], "flat sentence length", found[0][1])


def check_verbs(where, lines, findings):
    """Flags a content verb used 4 or more times per 300 words.

    A negated verb ("doesn't have") and "have to" don't count, because they don't state what something contains.
    """
    total = sum(len(words(strip_code(line))) for _, line in lines)
    for verb, forms in FLAT_VERBS.items():
        pattern = re.compile(r"(?<!n't )(?<!not )\b(" + "|".join(forms) + r")\b(?! to\b)", re.I)
        hits = [number for number, line in lines for _ in pattern.finditer(strip_code(line))]
        if len(hits) >= 4 and len(hits) * 300 >= 4 * total:
            findings.append((where, hits[0], "check", "same verb in many sentences",
                             f"'{verb}' {len(hits)} times in {total} words"))


def base_name(where):
    """Returns the file name of a path, which can use either kind of slash."""
    return where.replace("\\", "/").rsplit("/", 1)[-1]


def quotes_bad_examples(where):
    return base_name(where) in QUOTES_BAD_EXAMPLES


def density(where, lines, findings):
    """Returns the density line for the findings and words of 1 text, or None when it doesn't have any words.

    The markdown rules are about the layout of a PR or issue body, so they don't count as tells.
    """
    total = sum(len(words(strip_code(line))) for _, line in lines)
    if not total:
        return None
    layout = {rule for rule, _ in MARKDOWN}
    count = sum(1 for finding in findings if finding[0] == where and finding[3] not in layout)
    return f"{where}: tells: {count} in {total} words, {count * 100 / total:.1f} per 100"


@dataclasses.dataclass
class Text:
    """The checked lines of 1 file, draft or subject, as (number, line) pairs.

    `density` is False for a commit subject or code comments, which don't get a tells per 100 words line.
    """

    where: str
    lines: list
    density: bool = True


def check_text(where, text, markdown, findings):
    fence = Fence()
    lines = []
    for number, line in enumerate(text.splitlines(), 1):
        if fence.skip(line) or "[!" in line:
            continue
        check_line(where, number, line, markdown, findings)
        lines.append((number, line))
    if not quotes_bad_examples(where):
        check_paragraphs(where, lines, findings)
        check_verbs(where, lines, findings)
    return lines


def find_vale():
    """Returns the path of Vale and None, or None and the reason Vale isn't there."""
    path = os.environ.get("VALE")
    if path:
        if os.path.isfile(path):
            return path, None
        return None, f"vale not found: VALE points at a missing file, {path}"
    found = shutil.which("vale")
    return found, None if found else f"vale not found on PATH and VALE isn't set, install it with {install_hint()}"


def install_hint():
    if sys.platform == "win32":
        return "winget install errata-ai.Vale"
    if sys.platform == "darwin":
        return "brew install vale"
    return "https://github.com/errata-ai/vale/releases"


def vale_error(output):
    """Returns the reason in Vale's error output, which is a JSON object with a `Text` field or plain lines."""
    try:
        return json.loads(output)["Text"]
    except (ValueError, TypeError, KeyError):
        lines = [line.strip() for line in output.splitlines() if line.strip() not in ("", "{", "}")]
        return lines[0] if lines else "no output"


def check_vale(vale, texts, findings):
    """Runs Vale with the Tells style on the lines of each text and adds its alerts as check findings.

    Each text goes into its own file with its lines at their own line numbers and blank lines in between, so the
    line numbers of Vale's alerts point at the real file. Returns the reason when Vale fails, or None.
    """
    texts = [text for text in texts if text.lines and not quotes_bad_examples(text.where)]
    if not texts:
        return None
    failed = "vale failed: "
    with tempfile.TemporaryDirectory() as folder:
        names = {}
        for index, text in enumerate(texts):
            name = f"{index}.md"
            # Leading spaces would turn a line into an indented code block, which Vale skips.
            numbered = {number: line.lstrip() for number, line in text.lines}
            with open(os.path.join(folder, name), "w", encoding="utf-8", newline="\n") as file:
                file.write("\n".join(numbered.get(number, "") for number in range(1, max(numbered) + 1)) + "\n")
            names[name] = text
        try:
            result = subprocess.run([vale, "--no-global", "--no-exit", f"--config={VALE_CONFIG}", "--output=JSON", "."],
                                    cwd=folder, capture_output=True, text=True, encoding="utf-8", errors="replace",
                                    timeout=VALE_TIMEOUT)
        except subprocess.TimeoutExpired:
            return f"{failed}timed out after {VALE_TIMEOUT} seconds"
        except OSError as error:
            return f"{failed}{error}"
    try:
        alerts = json.loads(result.stdout or "{}")
    except ValueError:
        alerts = None
    if result.returncode or not isinstance(alerts, dict) or "Text" in alerts:
        return failed + vale_error(result.stdout or result.stderr)
    for path, items in alerts.items():
        text = names[base_name(path)]
        numbered = dict(text.lines)
        for alert in items:
            # Vale masks code spans with asterisks, so a masked match shows the real line instead.
            match = " ".join(alert["Match"].split())
            if not match or "***" in match:
                match = numbered.get(alert["Line"], "").strip()
            findings.append((text.where, alert["Line"], "check", alert["Check"], f"{alert['Message']} ({match})"))
    return None


def drop_twins(findings):
    """Drops a Vale alert on a line that already has the finding of the script's own rule for the same tell."""
    own = {(where, number, rule) for where, number, _, rule, _ in findings}
    return [finding for finding in findings
            if (finding[0], finding[1], TWINS.get(finding[3])) not in own]


def check_staged(findings):
    """Checks the added lines of the staged diff and returns them as a Text for each file."""
    texts = []
    diff = subprocess.run(["git", "-c", "core.quotepath=off", "diff", "--cached", "-U0", "--no-color"],
                          capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    added = {}
    path, number = None, 0
    for line in diff.splitlines():
        if line.startswith("+++ "):
            # Git ends the name with a tab when it contains a space.
            path = line[6:].rstrip("\t") if line.startswith("+++ b/") else None
            continue
        hunk = re.match(r"@@ -\S+ \+(\d+)", line)
        if hunk:
            number = int(hunk.group(1))
            continue
        if path and line.startswith("+"):
            added.setdefault(path, {})[number] = line[1:]
            number += 1

    for path, lines in added.items():
        if path.endswith(PROSE_FILES):
            # Reads the whole staged file so fences opened above an added line are known.
            staged = subprocess.run(["git", "show", f":{path}"], capture_output=True, text=True,
                                    encoding="utf-8", errors="replace").stdout
            fence = Fence()
            prose = []
            for number, line in enumerate(staged.splitlines(), 1):
                if not fence.skip(line) and "[!" not in line:
                    prose.append((number, line))
            added_prose = [(number, line) for number, line in prose if number in lines]
            for number, line in added_prose:
                check_line(path, number, line, True, findings, staged=True)
            if not quotes_bad_examples(path):
                check_paragraphs(path, prose, findings, set(lines))
                check_verbs(path, added_prose, findings)
            texts.append(Text(path, added_prose))
        else:
            comments = []
            for number, line in lines.items():
                comment = comment_text(path, line)
                if comment:
                    check_line(path, number, comment, False, findings, comment=True)
                    comments.append((number, comment))
            texts.append(Text(path, comments, density=False))

    names = subprocess.run(["git", "diff", "--cached", "--name-only", "-z"],
                           capture_output=True).stdout.split(b"\0")
    for name in filter(None, names):
        blob = subprocess.run(["git", "show", b":" + name], capture_output=True).stdout
        if b"\0" in blob and not blob.startswith((b"\x89PNG", b"GIF8", b"\xff\xd8", b"PK")):
            text_like = blob.count(b"\0") < len(blob) // 20
            if text_like:
                findings.append((name.decode(errors="replace"), 0, "hard", "NUL byte in a text file", ""))
    return texts


def explain(rule):
    """Returns the row of a rule in tells.md as `label: value` lines, or None when tells.md doesn't list the rule.

    A row lists the rules that flag it in backticks in its last column.
    """
    with open(TELLS, encoding="utf-8") as file:
        level, header = None, None
        for line in file:
            if line.startswith("## "):
                level, header = line[3:].strip(), None
            elif not line.startswith("|"):
                header = None
            elif header is None:
                header = [cell.strip() for cell in line.strip().strip("|").split("|")]
            elif not set(line.strip()) <= set("|-: "):
                cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
                if f"`{rule}`" in cells[-1]:
                    return "\n".join([f"Level: {level}"] + [f"{name}: {cell}" for name, cell in zip(header, cells)])
    return None


def prints_before_vale(finding):
    """Returns whether the commit guard reads a finding, so a Vale that hangs or crashes can't hide it."""
    return finding[2] != "check"


def print_finding(finding):
    where, number, kind, rule, excerpt = finding
    knob = " (`{} {}`)".format(*PICKED[rule]) if rule in PICKED else ""
    print(f"{where}:{number}: {kind}: {rule}: {excerpt[:160]}{knob}")


def main(args):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stdin.reconfigure(encoding="utf-8", errors="replace")
    findings, texts = [], []
    if not args:
        texts.append(Text("<stdin>", check_text("<stdin>", sys.stdin.read(), True, findings)))
    elif args[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0
    elif args[0] == "--explain":
        rule = " ".join(args[1:])
        row = explain(rule)
        print(row or f"tells.md doesn't list a rule called '{rule}'")
        return 0 if row else 1
    elif args[0] == "--staged":
        texts = check_staged(findings)
    elif args[0] == "--text":
        text = " ".join(args[1:])
        texts.append(Text("<text>", check_text("<text>", text, False, findings), density=False))
        check_subject(text, findings)
    else:
        for path in args:
            with open(path, encoding="utf-8", errors="replace") as file:
                texts.append(Text(path, check_text(path, file.read(), path.endswith(PROSE_FILES), findings)))

    knob_files = read_knob_files()
    findings = [finding for finding in findings if is_on(finding[3], knob_files)]

    # Returns before the Vale lookup, because no rule has a line to read. A staged file with a NUL byte has a finding
    # but no lines, because git shows it as binary.
    if not findings and not any(text.lines for text in texts):
        print("0 hard, 0 to check")
        return 0

    for finding in filter(prints_before_vale, findings):
        print_finding(finding)
    sys.stdout.flush()

    # Stops before the summary line when Vale is missing or fails, because a run without Vale's rules would pass as
    # clean.
    vale, reason = find_vale()
    if vale:
        reason = check_vale(vale, texts, findings)
    if reason:
        print(reason, file=sys.stderr)
        return 2
    findings = drop_twins(findings)

    # Vale's findings come last, so a stable sort by file and line puts them next to the script's own.
    order = {}
    for finding in findings:
        order.setdefault(finding[0], len(order))
    for finding in sorted(findings, key=lambda finding: (order[finding[0]], finding[1])):
        if not prints_before_vale(finding):
            print_finding(finding)
    for text in texts:
        line = text.density and density(text.where, text.lines, findings)
        if line:
            print(line)
    hard = sum(1 for finding in findings if finding[2] == "hard")
    print(f"{hard} hard, {len(findings) - hard} to check")
    return 1 if hard else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
