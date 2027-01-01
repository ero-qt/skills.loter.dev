// The parts that the PreToolUse hooks for Bash and PowerShell commands share: the command parser, the reader for git
// calls, the slip log and the reply to Claude Code.

const { spawnSync } = require('child_process');
const fs = require('fs');
const path = require('path');
const { dataDirOf } = require('../../work-ethic/scripts/knobs');

const CHECKED_TOOLS = ['Bash', 'PowerShell'];
const GIT_VALUE_OPTIONS = ['-c', '--config-env', '--git-dir', '--namespace'];
const HEREDOC = /<<-?\s*(['"]?)([\w.-]+)\1/;
const HEREDOC_START = new RegExp(`^${HEREDOC.source}`);
const LINE_BREAKS = { n: '\n', r: '\r' };
const ANSI_C_ESCAPES = { ...LINE_BREAKS, t: '\t', '\\': '\\', '\'': '\'', '"': '"' };
const PREFIX_WORDS = ['!', '{', 'command', 'do', 'elif', 'else', 'exec', 'if', 'nohup', 'then', 'time', 'until',
    'while'];

const dataDir = dataDirOf();

function git(cwd, ...args) {
    const result = spawnSync('git', args, { cwd, encoding: 'utf8', maxBuffer: 64 * 1024 * 1024, timeout: 30000 });
    return result.status === 0 ? result.stdout : null;
}

// Splits a command into words and operators the way Bash or PowerShell does, close enough to find a commit in it.
// A Bash heredoc body goes to the `heredocs` list of the command it belongs to.
function parseCommands(text, powershell) {
    const commands = [{ words: [], heredocs: [] }];
    const escape = powershell ? '`' : '\\';
    let word = null;
    let pendingHeredocs = [];
    let substitutions = 0;
    let i = 0;

    const current = () => commands[commands.length - 1];
    const append = (value) => {
        word = (word || '') + value;
    };
    const appendEscaped = (char) => {
        append((powershell && LINE_BREAKS[char]) || char);
    };
    const endWord = () => {
        if (word !== null) {
            current().words.push(word);
            word = null;
        }
    };
    const endCommand = () => {
        endWord();
        commands.push({ words: [], heredocs: [] });
    };

    while (i < text.length) {
        const char = text[i];
        if (char === '\n') {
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
            endCommand();
        } else if (/\s/.test(char)) {
            endWord();
            i++;
        } else if (text.startsWith('&&', i) || text.startsWith('||', i)) {
            endCommand();
            i += 2;
        } else if (char === ';' || char === '|' || char === '&') {
            endCommand();
            i++;
        } else if (char === '(' && word !== null && word.endsWith('$')) {
            append(char);
            substitutions++;
            i++;
        } else if (char === ')' && substitutions > 0) {
            append(char);
            substitutions--;
            i++;
        } else if (char === '(' || char === ')') {
            endCommand();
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
                    append(text[i++]);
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
            append(char);
            i++;
        }
    }

    endWord();
    return commands.filter((command) => command.words.length);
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

// Returns the folder, subcommand and arguments of a git command. Returns null for any other command.
function readGitCall(args, dir) {
    if (!/(^|[\\/])git(\.exe)?$/i.test(args[0] || '')) {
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

function hard(rule, detail) {
    return { rule, kind: 'hard', detail };
}

function log(findings, target) {
    try {
        const time = new Date().toISOString();
        fs.mkdirSync(dataDir, { recursive: true });
        fs.appendFileSync(path.join(dataDir, 'slips.jsonl'),
            findings.map(({ rule, kind, detail }) => JSON.stringify({ time, check: target, rule, kind, detail }) + '\n')
                .join(''));
    } catch {
        // An unwritable log never blocks the commit decision.
    }
}

function respond(findings, target) {
    if (!findings.length) {
        return;
    }

    log(findings, target);
    const hints = new Set(findings.map((finding) => finding.hint).filter(Boolean));
    const lines = findings.map((finding) => `- ${finding.rule}: ${finding.detail}`).concat([...hints]);
    const output = { hookEventName: 'PreToolUse' };
    if (findings.some((finding) => finding.kind === 'hard')) {
        output.permissionDecision = 'deny';
        output.permissionDecisionReason = [`${target}-guard denied this ${target}:`, ...lines].join('\n');
    } else {
        output.additionalContext = [`${target}-guard let this ${target} through with a warning:`, ...lines].join('\n');
    }

    process.stdout.write(JSON.stringify({ hookSpecificOutput: output }));
}

// Runs `check` on the event from stdin when a Bash or PowerShell command is about to run, then logs the findings and
// replies with them. `target` is what the hook checks, like `commit` for commit-guard.js.
function runHook(target, check) {
    let input = '';
    process.stdin.on('data', (chunk) => { input += chunk; });
    process.stdin.on('end', () => {
        let findings = [];
        try {
            const event = JSON.parse(input);
            const command = event.tool_input && event.tool_input.command;
            if (CHECKED_TOOLS.includes(event.tool_name) && typeof command === 'string') {
                findings = check(event);
            }
        } catch {
            // A broken event never fails the tool call.
        }

        respond(findings, target);
    });
}

module.exports = { commandWords, dataDir, git, hard, HEREDOC, parseCommands, readGitCall, runHook };
