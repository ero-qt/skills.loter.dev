// Runs on PreToolUse before Bash, Monitor or PowerShell runs a command and denies 2 kinds of commands, also inside
// command substitutions.
//
// A command that only waits:
// - every part of it is a sleep or does no work next to one, like `echo`, `cd` or `wait`,
// - a loop in the foreground has a sleep in it,
// - it sleeps for more than 30 seconds, in the foreground counted over all its sleeps.
// A loop in the background passes because its end wakes the session. Monitor always passes because it runs in the
// background.
// A sleep inside the text of another command, like `bash -c`, `ssh` or `timeout`, passes too.
//
// A `gh pr merge --rebase` or `gh pr update-branch --rebase` in a repo with signed commits, because GitHub rewrites the
// commits without their signatures. It passes when the command is for a repo that isn't a remote of its folder.
//
// Every denial goes to slips.jsonl in the plugin data folder.
//
// The argument `wait` or `rebase` picks that check alone, because plugin.json has a hook for each and a command that
// matches both hooks would get every finding twice. Without an argument both checks run.

const path = require('path');
const { BLOCK_END, commandWords, git, hard, parseCommands, runHook, runsProgram,
    withFolders } = require('./command-hook');

const LONGEST_PAUSE_SECONDS = 30;
const IDLE_COMMANDS = [':', 'cd', 'date', 'echo', 'exit', 'printf', 'set-location', 'true', 'wait', 'write-host',
    'write-output'];
// A command substitution or a redirect to a file makes `echo` do more than print.
const WORK_IN_WORD = /\$\(|`|>(?!&)/;
const LIST_LOOPS = ['for', 'select'];
const BASH_LOOPS = [...LIST_LOOPS, 'until', 'while'];
const OUTPUT_REDIRECT = /^[1&]?>(?!&)/;
const BLOCK_ENDS = { '(': ')', '{': '}', case: 'esac', for: 'done', if: 'fi', select: 'done', until: 'done',
    while: 'done' };
const BLOCK_WORDS = Object.entries(BLOCK_ENDS).flat();
const POWERSHELL_LOOPS = ['do', 'for', 'foreach', 'while'];
const UNIT_SECONDS = { '': 1, s: 1, m: 60, h: 3600, d: 86400 };
const WAIT_INSTEAD = 'Run the work itself in the foreground with a timeout that fits. Start longer work in '
    + 'the background and end the turn. The work wakes the session when it ends.';
const LOOP_INSTEAD = 'Wait with a loop in the background that checks until something is ready, like '
    + '`until <check>; do sleep 5; done`. Its end wakes the session.';

const GH_REBASES = ['pr merge', 'pr update-branch'];
// The flags of `gh pr merge` that take a value.
const GH_VALUE_FLAGS = ['author-email', 'body', 'body-file', 'match-head-commit', 'repo', 'subject'];
const GH_SHORT_FLAGS = { A: 'author-email', b: 'body', F: 'body-file', h: 'help', R: 'repo', r: 'rebase',
    t: 'subject' };
// Matches words joined by `\0`, so a word with a whole command substitution in it doesn't count.
const GH_REPO_ASSIGNMENT = /(?:^|\0)(?:\$env:GH_REPO\0?=\0?|GH_REPO=)([^\0]*)/i;
const LASTING_ASSIGNMENT = /^(declare$|export$|\$env:)/i;
const PR_URL = /^https?:\/\/[^/]+\/([^/]+\/[^/]+)\/pull\/\d+/i;
const TRUE_VALUE = /^(1|t|true)$/i;
const SIGNED_LOOKBACK = 50;
const STAGES = path.join(__dirname, '..', 'references', 'stages.md');
const REBASE_INSTEAD = 'Rebase locally and push with `--force-with-lease`, or merge with `--merge`. The rule is under '
    + `"Push and after the PR" in ${STAGES}`;

// Adds up the arguments of GNU sleep. Returns 0 when one of them can't be read, like a variable.
function bashSleepSeconds(args) {
    let seconds = 0;
    for (const arg of args) {
        const match = arg.match(/^(\d+\.?\d*|\.\d+|inf(?:inity)?)([smhd]?)$/i);
        if (!match) {
            return 0;
        }
        seconds += (/^inf/i.test(match[1]) ? Infinity : Number(match[1])) * UNIT_SECONDS[match[2]];
    }

    return seconds;
}

// Reads the duration of Start-Sleep. Returns 0 when it can't be read, like a variable.
function powershellSleepSeconds(args) {
    const match = args.filter((arg) => arg !== '}').join(' ').match(/^(?:-(s\w*|m\w*)[: ])?(\d*\.?\d+)$/i);
    if (!match) {
        return 0;
    }

    return Number(match[2]) / (/^m/i.test(match[1] || '') ? 1000 : 1);
}

// Returns a function that takes each command in order and returns the block it is in. `listStart` of a block is the
// index of the first sleep in the current list of commands, which a `&` detaches as a whole.
function bashBlockTracker(sleeps, outerLoop) {
    const blocks = [{ inLoop: outerLoop, listStart: sleeps.length }];
    return (words) => {
        const args = commandWords(words);
        const keywords = words.slice(0, words.length - args.length).concat(args.slice(0, 1));
        for (const word of keywords.filter((item) => BLOCK_ENDS[item])) {
            const inLoop = blocks[blocks.length - 1].inLoop || BASH_LOOPS.includes(word);
            blocks.push({ word, inLoop, listStart: sleeps.length });
        }

        const [end] = (args[0] || '').match(BLOCK_END) || [];
        if (end) {
            const start = blocks.map(({ word }) => BLOCK_ENDS[word]).lastIndexOf(end);
            // A `)` in a `case` ends a pattern, and a word like `done` in parentheses can't end a block around them.
            const barrier = end === ')' ? 'case' : '(';
            if (start > 0 && !blocks.slice(start + 1).some(({ word }) => word === barrier)) {
                blocks.length = start;
            }
        }
        return blocks[blocks.length - 1];
    };
}

// Does the same as `bashBlockTracker` for PowerShell, where the braces show what is in the loop. All commands share 1
// `listStart`.
function powershellBlockTracker(sleeps, outerLoop) {
    const blocks = [];
    const script = { inLoop: outerLoop, listStart: sleeps.length };
    let loopStarts = false;
    return (words) => {
        script.inLoop = outerLoop || blocks.includes(true);
        words.forEach((word, index) => {
            const startsCommand = index === 0 || words[index - 1] === '{';
            if (startsCommand && POWERSHELL_LOOPS.includes(word.toLowerCase())) {
                loopStarts = true;
            } else if (word === '{') {
                blocks.push(loopStarts);
                loopStarts = false;
                script.inLoop = script.inLoop || blocks.includes(true);
            } else if (word === '}') {
                blocks.pop();
            }
        });
        return script;
    };
}

// Adds each sleep of the commands to `sleeps`, also the ones in command substitutions. Returns true when the commands
// don't do any work.
function readSleeps(commands, powershell, sleeps, { captured = false, inLoop = false } = {}) {
    const sleepName = powershell ? /^(start-sleep|sleep)$/i : /^sleep$/;
    const sleepSeconds = powershell ? powershellSleepSeconds : bashSleepSeconds;
    const enterBlock = (powershell ? powershellBlockTracker : bashBlockTracker)(sleeps, inLoop);
    let block = { inLoop };
    let onlySleeps = true;
    for (const { words, separator, substitutions } of commands) {
        const [name, ...args] = commandWords(words);
        const outerBlock = block;
        block = enterBlock(words);

        // The list of a `for` loop is read once, before the loop.
        const repeated = LIST_LOOPS.includes(name) ? outerBlock.inLoop : block.inLoop;
        for (const list of substitutions) {
            readSleeps(list, powershell, sleeps, { captured: true, inLoop: repeated });
        }

        if (sleepName.test(name)) {
            const redirect = args.findIndex((arg) => /[<>]/.test(arg));
            const times = redirect < 0 ? args : args.slice(0, redirect);
            sleeps.push({ seconds: sleepSeconds(times), inLoop: block.inLoop, detached: false });
        } else {
            // A command of only keywords or assignments doesn't have a name.
            const idle = name === undefined || BLOCK_WORDS.includes(name)
                || IDLE_COMMANDS.includes(name.toLowerCase());
            if (!idle || words.some((word) => WORK_IN_WORD.test(word))) {
                onlySleeps = false;
            }
        }

        // A command substitution also waits for its background commands, unless their output goes somewhere else.
        if (separator === '&' && (!captured || words.some((word) => OUTPUT_REDIRECT.test(word)))) {
            sleeps.slice(block.listStart).forEach((sleep) => { sleep.detached = true; });
        }
        if (['&', ';', '\n'].includes(separator)) {
            block.listStart = sleeps.length;
        }
    }

    return onlySleeps;
}

function findWait({ event, commands, powershell }) {
    if (event.tool_name === 'Monitor') {
        return [];
    }

    const sleeps = [];
    const onlySleeps = readSleeps(commands, powershell, sleeps);
    const deny = (detail, hint = WAIT_INSTEAD) => [hard('wait', detail, hint)];
    if (sleeps.length && onlySleeps) {
        return deny('the command only sleeps');
    }

    const background = event.tool_input.run_in_background === true;
    const waits = sleeps.filter((sleep) => !sleep.detached);
    if (!background && waits.some((sleep) => sleep.inLoop)) {
        return deny('the loop sleeps in the foreground. A loop that checks until something is ready runs in the '
            + 'background.');
    }

    const pauses = waits.filter((sleep) => !sleep.inLoop).map((sleep) => sleep.seconds);
    const longest = background ? Math.max(0, ...pauses) : pauses.reduce((total, seconds) => total + seconds, 0);
    if (longest <= LONGEST_PAUSE_SECONDS) {
        return [];
    }
    return deny(`the command sleeps for more than ${LONGEST_PAUSE_SECONDS} seconds`,
        background ? LOOP_INSTEAD : WAIT_INSTEAD);
}

// Reads the positional arguments and flags of a gh command. Returns null for any other command. A flag without a value
// is `true`. Short flags can come joined, like `-rd`.
function readGhCall(args) {
    if (!runsProgram(args, 'gh')) {
        return null;
    }

    const positional = [];
    const flags = {};
    for (let index = 1; index < args.length && args[index] !== '--'; index++) {
        const arg = args[index];
        const long = arg.match(/^--([^=]+)(?:=(.*))?$/s);
        if (long) {
            const [, flag, joined = GH_VALUE_FLAGS.includes(flag) ? args[++index] : 'true'] = long;
            flags[flag] = joined;
        } else if (/^-[^-]/.test(arg)) {
            for (let at = 1; at < arg.length; at++) {
                const flag = GH_SHORT_FLAGS[arg[at]] || arg[at];
                const joined = arg.slice(at + 1);
                if (GH_VALUE_FLAGS.includes(flag)) {
                    flags[flag] = joined.replace(/^=/, '') || args[++index];
                    break;
                } else if (joined.startsWith('=')) {
                    flags[flag] = joined.slice(1);
                    break;
                }
                flags[flag] = 'true';
            }
        } else {
            positional.push(arg);
        }
    }

    return { positional, flags };
}

// Returns the `owner/name` of a repo from its name or URL. Leaves the host out because an SSH remote can have an alias
// there.
function repoName(repo) {
    return repo.replace(/\/$/, '').replace(/\.git$/, '').split(/[/:]/).slice(-2).join('/').toLowerCase();
}

function isRemote(dir, repo) {
    const remotes = (git(dir, 'remote', '-v') || '').split(/\r?\n/).filter(Boolean);
    return remotes.some((line) => repoName(line.split(/\s+/)[1]) === repoName(repo));
}

// True when git is set to sign commits in the repo or the user signed 1 of the newest commits. Anything git can't
// read counts as not signed.
function isSignedRepo(dir) {
    if ((git(dir, 'config', '--type=bool', 'commit.gpgsign') || '').trim() === 'true') {
        return true;
    }

    const email = (git(dir, 'config', 'user.email') || '').trim();
    if (!email) {
        return false;
    }

    // Filters by committer because GitHub signs the merges made on its site with the user as the author.
    const commits = git(dir, 'rev-list', '--format=raw', '--fixed-strings', '--regexp-ignore-case',
        `--max-count=${SIGNED_LOOKBACK}`, `--committer=<${email}>`, 'HEAD', '--');
    // Looks for the raw header because `%G?` prints `N` without an allowed signers file. A `gpgsig` in the message
    // doesn't match because the raw format indents the message.
    return (commits || '').includes('\ngpgsig');
}

// Returns the value that a command gives GH_REPO, or undefined. `lasting` is true when the next commands get it too.
function readGhRepo(words, args) {
    const lasting = args.length === 0 || LASTING_ASSIGNMENT.test(args[0]);
    const assignments = lasting ? words : words.slice(0, words.length - args.length);
    const [, repo] = assignments.join('\0').match(GH_REPO_ASSIGNMENT) || [];
    return { repo, lasting };
}

function findGithubRebase({ calls }) {
    let envRepo = process.env.GH_REPO;
    for (const { words, args, dir } of calls) {
        const { repo = envRepo, lasting } = readGhRepo(words, args);
        envRepo = lasting ? repo : envRepo;

        const { positional, flags } = readGhCall(args) || { positional: [], flags: {} };
        const subcommand = positional.slice(0, 2).join(' ');
        if (!GH_REBASES.includes(subcommand) || !TRUE_VALUE.test(flags.rebase) || flags.help) {
            continue;
        }

        const [, urlRepo] = positional.map((arg) => arg.match(PR_URL)).find(Boolean) || [];
        const named = [flags.repo || repo, urlRepo].filter(Boolean);
        if (named.every((name) => isRemote(dir, name)) && isSignedRepo(dir)) {
            const detail = `\`gh ${subcommand} --rebase\` makes GitHub rewrite the commits without their signatures`;
            return [hard('github rebase', detail, REBASE_INSTEAD)];
        }
    }

    return [];
}

// Makes a word of each brace in PowerShell, where `{Start-Sleep 2}` works without spaces.
function splitBraces(command) {
    const words = command.words.flatMap((word) => word.split(/([{}])/).filter(Boolean));
    return { ...command, words, substitutions: command.substitutions.map((list) => list.map(splitBraces)) };
}

function check(event) {
    const powershell = event.tool_name === 'PowerShell';
    const parsed = parseCommands(event.tool_input.command, powershell);
    const commands = powershell ? parsed.map(splitBraces) : parsed;
    const calls = withFolders(commands, event.cwd || process.cwd());
    return Object.entries(CHECKS)
        .filter(([name]) => !only || name === only)
        .flatMap(([, find]) => find({ event, commands, calls, powershell }));
}

const CHECKS = { wait: findWait, rebase: findGithubRebase };
const only = process.argv[2];
const names = Object.keys(CHECKS);
if (only && !names.includes(only)) {
    console.error(`unknown check ${only}, expected ${names.join(', ')}`);
    process.exit(1);
}

runHook('command', check);
