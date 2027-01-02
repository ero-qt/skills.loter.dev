// The parts that the hooks for shell commands share: the command parser, the reader for git calls, the slip log and the
// reply to Claude Code.

const { spawnSync } = require('child_process');
const fs = require('fs');
const path = require('path');
const { dataDirOf } = require('../../work-ethic/scripts/knobs');

// Monitor runs its command in Bash.
const CHECKED_TOOLS = ['Bash', 'Monitor', 'PowerShell'];
const GIT_VALUE_OPTIONS = ['-c', '--config-env', '--git-dir', '--namespace'];
const HEREDOC = /<<-?\s*\\?(['"]?)([\w.-]+)\1/;
const HEREDOC_START = new RegExp(`^${HEREDOC.source}`);
const BLOCK_END = /^(done|esac|fi|[)}])(?=[<>]|$)/;
const REDIRECT = /^(\d*[<>]|&>)[<>]*&?/;
// `*>` redirects all streams in PowerShell, but in Bash the `*` is a glob in front of the redirect.
const POWERSHELL_REDIRECT = /^([\d*]?>|<)[<>]*&?/;
const LINE_BREAKS = { n: '\n', r: '\r' };
const ANSI_C_ESCAPES = { ...LINE_BREAKS, t: '\t', '\\': '\\', '\'': '\'', '"': '"' };
const PREFIX_WORDS = ['!', '{', 'command', 'do', 'elif', 'else', 'exec', 'if', 'nohup', 'then', 'time', 'until',
    'while'];

const dataDir = dataDirOf();

function git(cwd, ...args) {
    const result = spawnSync('git', args, { cwd, encoding: 'utf8', maxBuffer: 64 * 1024 * 1024, timeout: 30000 });
    return result.status === 0 ? result.stdout : null;
}

// Splits a command line into its commands and their words the way Bash or PowerShell does, close enough to find the
// programs it runs. A Bash heredoc body goes to the `heredocs` list of the command it belongs to. `separator` is the
// operator or line break that ends the command. In Bash, `(` and `)` are commands of their own. A command substitution
// stays in its word as it is, and `substitutions` has the list of commands in each one. `closing` stops the parser at
// that character, and `end` is the place where it stopped.
function parse(text, powershell, start = 0, closing = undefined) {
    const commands = [];
    const escape = powershell ? '`' : '\\';
    let word = null;
    let pendingHeredocs = [];
    let parentheses = 0;
    let i = start;

    const current = () => commands[commands.length - 1];
    const append = (value) => {
        word = (word || '') + value;
    };
    const appendEscaped = (char) => {
        append((powershell && LINE_BREAKS[char]) || char);
    };
    const appendUnescaped = () => {
        const inParentheses = text.startsWith('$(', i);
        if (!inParentheses && (powershell || text[i] !== '`')) {
            append(text[i++]);
            return;
        }

        const inner = inParentheses ? parse(text, powershell, i + 2, ')') : parse(text, powershell, i + 1, '`');
        current().substitutions.push(inner.commands);
        append(text.slice(i, inner.end + 1));
        i = inner.end + 1;
    };
    const endWord = () => {
        if (word !== null) {
            current().words.push(word);
            word = null;
        }
    };
    const startCommand = () => {
        commands.push({ words: [], heredocs: [], substitutions: [] });
    };
    const endCommand = (separator) => {
        endWord();
        current().separator = separator;
        startCommand();
    };

    startCommand();
    while (i < text.length) {
        const char = text[i];
        if (char === closing && !parentheses) {
            break;
        } else if (char === '\n') {
            endWord();
            const owner = current();
            i++;
            for (const delimiter of pendingHeredocs) {
                const lines = [];
                while (i < text.length) {
                    let end = text.indexOf('\n', i);
                    end = end < 0 ? text.length : end;
                    const line = text.slice(i, end);
                    i = end + 1;
                    if (line.replace(/^\t+/, '').trim() === delimiter) {
                        break;
                    }
                    lines.push(line);
                }
                owner.heredocs.push(lines.join('\n'));
            }
            pendingHeredocs = [];
            endCommand(char);
        } else if (/\s/.test(char)) {
            endWord();
            i++;
        } else if (text.startsWith('&&', i) || text.startsWith('||', i)) {
            endCommand(text.slice(i, i + 2));
            i += 2;
        } else if (word === null && (char === '#' || (powershell && text.startsWith('<#', i)))) {
            const end = text.indexOf(char === '#' ? '\n' : '#>', i);
            i = end < 0 ? text.length : end;
        } else if (char === '&' && (text[i + 1] === '>' || (word || '').endsWith('>'))) {
            append(char);
            i++;
        } else if (char === ';' || char === '|' || char === '&') {
            endCommand(char);
            i++;
        } else if (char === '(' || char === ')') {
            parentheses += char === '(' ? 1 : -1;
            endCommand();
            if (!powershell) {
                current().words.push(char);
            }
            i++;
        } else if (!powershell && text.startsWith('<<', i)) {
            endWord();
            const match = text.slice(i).match(HEREDOC_START);
            if (match) {
                pendingHeredocs.push(match[2]);
                i += match[0].length;
            } else {
                i += 2;
            }
        } else if (powershell && word === null && /^@['"]\r?\n/.test(text.slice(i, i + 4))) {
            const start = text.indexOf('\n', i) + 1;
            const close = text.slice(start).match(new RegExp(`(^|\\r?\\n)${text[i + 1]}@`));
            const end = close ? start + close.index : text.length;
            append(text.slice(start, end));
            i = close ? end + close[0].length : text.length;
        } else if (!powershell && text.startsWith("$'", i)) {
            i += 2;
            while (i < text.length && text[i] !== "'") {
                if (text[i] === '\\') {
                    append(ANSI_C_ESCAPES[text[i + 1]] || text.slice(i, i + 2));
                    i += 2;
                } else {
                    append(text[i++]);
                }
            }
            append('');
            i++;
        } else if (char === "'") {
            i++;
            while (i < text.length) {
                if (text[i] !== "'") {
                    append(text[i++]);
                } else if (powershell && text[i + 1] === "'") {
                    append("'");
                    i += 2;
                } else {
                    break;
                }
            }
            append('');
            i++;
        } else if (char === '"') {
            i++;
            while (i < text.length) {
                if (powershell && text.startsWith('""', i)) {
                    append('"');
                    i += 2;
                } else if (text[i] === '"') {
                    break;
                } else if (text[i] === escape && i + 1 < text.length && (powershell || '"\\$`'.includes(text[i + 1]))) {
                    appendEscaped(text[i + 1]);
                    i += 2;
                } else {
                    appendUnescaped();
                }
            }
            append('');
            i++;
        } else if (char === escape && i + 1 < text.length) {
            if (text[i + 1] !== '\n') {
                appendEscaped(text[i + 1]);
            }
            i += 2;
        } else {
            appendUnescaped();
        }
    }

    endWord();
    const filled = commands.filter((command) => command.words.length);
    return { commands: powershell ? filled : filled.flatMap(splitBlockWords), end: i };
}

function parseCommands(text, powershell) {
    return parse(text, powershell).commands;
}

// Makes the words after a parenthesis or a block end a command of their own, like in `a) sleep 5`, `(sleep 5)` or
// `fi done`.
function splitBlockWords(command) {
    const { words } = command;
    const startsWithBlock = words[0] === '(' || BLOCK_END.test(words[0]);
    if (!startsWithBlock || words.length === 1 || REDIRECT.test(words[1])) {
        return [command];
    }
    return [{ words: words.slice(0, 1), heredocs: [], substitutions: [] },
        ...splitBlockWords({ ...command, words: words.slice(1) })];
}

// Drops the words in front of the command itself, like `VAR=1`, `env -i`, `{`, `then` or `while`.
function commandWords(words) {
    let index = 0;
    let afterEnv = false;
    while (index < words.length) {
        const item = words[index];
        if (item === 'env') {
            afterEnv = true;
        } else if (!PREFIX_WORDS.includes(item) && !/^\w+=/.test(item) && !(afterEnv && item.startsWith('-'))) {
            break;
        }
        index++;
    }

    return words.slice(index);
}

// Returns the folder that the next command runs in, which only a `cd` changes.
function folderAfterCd(args, dir) {
    return /^(cd|set-location|pushd)$/i.test(args[0] || '') && args[1] ? path.resolve(dir, args[1]) : dir;
}

// Returns each command with its `args` and the folder it runs in, after the commands of its command substitutions.
// Those are `captured`. A `cd` in parentheses or in a substitution only counts in there.
function withFolders(commands, cwd, captured = false) {
    let dir = cwd;
    const outerDirs = [];
    return commands.flatMap((command) => {
        const { words, substitutions } = command;
        if (words[0] === '(') {
            outerDirs.push(dir);
        } else if (words[0] === ')') {
            dir = outerDirs.pop() || dir;
        }

        const inner = substitutions.flatMap((list) => withFolders(list, dir, true));
        const args = commandWords(words);
        dir = folderAfterCd(args, dir);
        return [...inner, { ...command, args, dir, captured }];
    });
}

// True when the command runs the program `name`, also by its path or with `.exe`.
function runsProgram(args, name) {
    return new RegExp(`(^|[\\\\/])${name}(\\.exe)?$`, 'i').test(args[0] || '');
}

// Returns the folder, subcommand and arguments of a git command. Returns null for any other command.
function readGitCall(args, dir) {
    if (!runsProgram(args, 'git')) {
        return null;
    }

    let index = 1;
    let gitDir = dir;
    while (index < args.length && args[index].startsWith('-')) {
        const option = args[index];
        const workTree = option.match(/^--work-tree=(.+)$/s);
        if ((option === '-C' || option === '--work-tree') && args[index + 1]) {
            gitDir = path.resolve(gitDir, args[index + 1]);
            index += 2;
        } else if (workTree) {
            gitDir = path.resolve(gitDir, workTree[1]);
            index++;
        } else if (GIT_VALUE_OPTIONS.includes(option)) {
            index += 2;
        } else {
            index++;
        }
    }

    return { dir: gitDir, subcommand: args[index], args: args.slice(index + 1) };
}

// Returns how many words the redirect at `index` takes, like 1 for `2>&1`, 2 for `> log` and 0 for any other word. It
// counts a quoted `>` in an option value as a redirect because the parser removes quotes, so callers only pass words
// that aren't option values.
function redirectLength(args, index, powershell) {
    const [operator] = args[index].match(powershell ? POWERSHELL_REDIRECT : REDIRECT) || [];
    if (operator === undefined) {
        return 0;
    }
    return operator === args[index] ? 2 : 1;
}

// `hint` says what to do instead. Findings with the same hint show it once.
function hard(rule, detail, hint) {
    return { rule, kind: 'hard', detail, hint };
}

function log(findings, target) {
    try {
        const time = new Date().toISOString();
        fs.mkdirSync(dataDir, { recursive: true });
        fs.appendFileSync(path.join(dataDir, 'slips.jsonl'),
            findings.map(({ rule, kind, detail }) => JSON.stringify({ time, check: target, rule, kind, detail }) + '\n')
                .join(''));
    } catch {
        // An unwritable log never stops a guard from replying.
    }
}

function respond(findings, target, hookEventName) {
    const output = { hookEventName };
    const context = findings.filter((finding) => finding.kind === 'note').map((finding) => finding.detail);
    const slips = findings.filter((finding) => finding.kind !== 'note');
    if (slips.length) {
        log(slips, target);
        const hints = new Set(slips.map((finding) => finding.hint).filter(Boolean));
        const lines = slips.map((finding) => `- ${finding.rule}: ${finding.detail}`).concat([...hints]);
        if (slips.some((finding) => finding.kind === 'hard')) {
            output.permissionDecision = 'deny';
            output.permissionDecisionReason = [`${target}-guard denied this ${target}:`, ...lines].join('\n');
        } else {
            context.unshift(`${target}-guard let this ${target} through with a warning:`, ...lines);
        }
    }
    if (context.length) {
        output.additionalContext = context.join('\n');
    }

    process.stdout.write(JSON.stringify({ hookSpecificOutput: output }));
}

// Runs `check` on the event from stdin before or after a shell command, then logs the findings and replies with them. A
// finding of kind `note` only adds its text to the reply and doesn't get logged. `target` is what the hook checks, like
// `commit` for commit-guard.js.
function runHook(target, check) {
    let input = '';
    process.stdin.on('data', (chunk) => { input += chunk; });
    process.stdin.on('end', () => {
        let event;
        let findings = [];
        try {
            event = JSON.parse(input);
            const command = event.tool_input && event.tool_input.command;
            if (CHECKED_TOOLS.includes(event.tool_name) && typeof command === 'string') {
                findings = check(event);
            }
        } catch {
            // A broken event never fails the tool call.
        }

        if (findings.length) {
            respond(findings, target, event.hook_event_name);
        }
    });
}

module.exports = { BLOCK_END, commandWords, dataDir, git, hard, HEREDOC, parseCommands, readGitCall, redirectLength,
    runHook, runsProgram, withFolders };
