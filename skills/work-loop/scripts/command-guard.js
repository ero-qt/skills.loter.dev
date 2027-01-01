// Runs on PreToolUse before Bash, Monitor or PowerShell runs a command and denies the command when it only waits, also
// inside command substitutions:
// - every part of it is a sleep or does no work next to one, like `echo`, `cd` or `wait`,
// - a loop in the foreground has a sleep in it,
// - it sleeps for more than 30 seconds, in the foreground counted over all its sleeps.
// A loop in the background passes because its end wakes the session. Monitor always passes because it runs in the
// background.
// A sleep inside the text of another command, like `bash -c`, `ssh` or `timeout`, passes too.
// Every denial goes to slips.jsonl in the plugin data folder.

const { BLOCK_END, commandWords, hard, parseCommands, runHook } = require('./command-hook');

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

// Makes a word of each brace in PowerShell, where `{Start-Sleep 2}` works without spaces.
function splitBraces(command) {
    const words = command.words.flatMap((word) => word.split(/([{}])/).filter(Boolean));
    return { ...command, words, substitutions: command.substitutions.map((list) => list.map(splitBraces)) };
}

function check(event) {
    const powershell = event.tool_name === 'PowerShell';
    const parsed = parseCommands(event.tool_input.command, powershell);
    const commands = powershell ? parsed.map(splitBraces) : parsed;
    return findWait({ event, commands, powershell });
}

runHook('command', check);
