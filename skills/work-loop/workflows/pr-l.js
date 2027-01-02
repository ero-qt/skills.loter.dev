export const meta = {
  name: 'pr-l',
  description: 'Run Plan, 1 Build per commit, Harden, 4 reviews and Fix for the commit series of a work-loop PR and return their ledger records',
  whenToUse: 'The commit series of a whole work-loop PR at scope pr whose largest commit is L. The driver runs the slice plan, state check, verify, gate and record itself.',
  phases: [
    { title: 'Plan', detail: 'research and plan each commit of the series in depth' },
    { title: 'Build', detail: 'the failing tests first, then the least code that passes, the doc change and the commit, for each commit' },
    { title: 'Harden', detail: 'attack the tests, then simplify, house style and docs in 1 pass, as fixups' },
    { title: 'Review', detail: '4 read-only review lenses on the whole branch at the same time' },
    { title: 'Fix', detail: 'fix or rebut each finding above nit, as fixups' },
  ],
}

// Generated from scripts/workflow-body.js by scripts/generate-workflows.js. Change those, then run the generator.

const CONFIG = {
  scope: 'pr',
  size: 'L',
  stages: ['plan', 'build', 'harden', 'review', 'fix'],
  lenses: ['correctness', 'design', 'tests', 'prose'],
  polish: ['simplify', 'style', 'docs'],
}

// args: subject of the commit in the commit workflows, commits ([{subject}] in order) in the pr workflows, docs (the
// docs knob: `repo`, `on` or `off`), sync (the items of the repo's `sync` list, each `<target>` or
// `<target> <- <trigger>`, ignored at docs off), spec, houseBrief, briefs (path of stage-briefs.md), ci (commands), base,
// ui (true when the change touches a UI), tests (`affected` narrows the test runs of the writing stages to the touched
// area, the default runs every CI command), models ({review, work}, each {model, effort}) and resumeNotes ({<label or
// stage>: note} for each agent that stopped).
// Returns {status, records, nits}, in the pr workflows also commits ([{subject, hash}]), plus {stage, reason} on a stop.
// The driver shows the nits in the gate. The script can't write files, so the driver writes each record to the ledger.

// CONFIG above has the scope, the size, the agent stages in order, the review lenses and the passes of the polish
// agent of Harden in order, as in the table of references/stages.md and the brief of Harden.
const { scope, size } = CONFIG
// Stages whose agents write files and end with the closing chain of their brief.
const WRITING = ['build', 'harden', 'fix']
// The first line of every agent prompt. references/cycle.md has the same wording.
const FOCUS = 'Focus exclusively on work. Send no or very few messages between swaths of tool calls.'

const text = { type: 'string' }
const flag = { type: 'boolean' }
const count = { type: 'integer', minimum: 0 }
const list = (items) => ({ type: 'array', items })
const filled = (items) => ({ ...list(items), minItems: 1 })
const object = (properties, required = Object.keys(properties)) => ({ type: 'object', properties, required })
const docEntry = {
  ...object({ file: text, change: text, none: text }, ['file']),
  anyOf: [{ required: ['change'] }, { required: ['none'] }],
}

const SCHEMAS = {
  plan: object({
    files: list(text),
    publicShape: text,
    tests: list(object({ name: text, pins: text })),
    risks: list(text),
    docs: list(text),
    research: filled(object({ source: text, date: text, finding: text })),
    angles: list(text),
    commits: list(object({ subject: text, files: list(text), tests: list(text) })),
  }, ['files', 'publicShape', 'tests', 'risks', 'docs', 'research', 'angles']),
  build: object({
    command: text,
    tests: list(text),
    assertion: text,
    green: flag,
    commands: filled(object({ command: text, lastLine: text })),
    staged: list(text),
    docs: list(docEntry),
    commit: text,
    reason: text,
  }, ['command', 'tests', 'assertion', 'green', 'commands', 'staged']),
  attack: object({
    testsAdded: count,
    bugsFixed: list(object({ test: text, fix: text })),
    survived: list(text),
    green: flag,
    reason: text,
  }, ['testsAdded', 'bugsFixed', 'survived', 'green']),
  polish: object({
    simplify: object({ cuts: list(object({ what: text, linesBefore: count, linesAfter: count })), checked: text }),
    style: object({ format: count, lint: count, brief: object({ passed: count, total: count }), siblings: list(text) }),
    docs: list(docEntry),
    green: flag,
    reason: text,
  }, ['style', 'docs', 'green']),
  review: object({
    verdict: text,
    findings: list(object({ severity: { enum: ['bug', 'design', 'prose', 'nit'] }, location: text, finding: text, trigger: text })),
  }),
  fix: object({
    fixed: list(object({ finding: text, change: text })),
    rebutted: list(object({ finding: text, why: text })),
    green: flag,
    reason: text,
  }, ['fixed', 'rebutted', 'green']),
}

const records = []
let nits = []
// The hash of each commit a pr workflow has built, in order.
const hashes = []

function result(fields) {
  const built = hashes.map((hash, index) => ({ subject: series[index].subject, hash }))
  return { ...fields, records, nits, ...(scope === 'pr' ? { commits: built } : {}) }
}

function stop(stage, reason) {
  log(`stopped at ${stage}: ${reason}`)
  return result({ status: 'stopped', stage, reason })
}

// A writing agent repairs what fails itself and only returns `green: false` when it can't get green, with the reason.
function reasonSuffix(reply) {
  return reply.reason ? `: ${reply.reason}` : ''
}

function record(stage, proof) {
  records.push({ stage, proof })
}

function runs(stage) {
  return CONFIG.stages.includes(stage)
}

function seriesLines() {
  return series.map((commit, index) => `${index + 1}. ${commit.subject}${hashes[index] ? `, ${hashes[index]}` : ''}`).join('\n')
}

// A note keyed by the label reaches 1 agent, like 1 commit of a series. A note keyed by the stage reaches every agent
// of that stage.
function inputs(stage, plan, label = stage) {
  const lines = [
    FOCUS,
    'Reply: terse full (fragments, no articles, no filler). Repo text: full sentences.',
    `Stage: ${stage}. Follow "Every stage" and "${stage}" of ${args.briefs}.`,
    scope === 'pr'
      ? `Scope: pr, stages of size ${size}. Commits:\n${seriesLines()}`
      : `Commit: ${args.subject} (size ${size})`,
    `Spec: ${args.spec}`,
    `House brief: ${args.houseBrief}`,
    `CI commands:\n${args.ci.map((command) => `- ${command}`).join('\n')}`,
    scope === 'pr' ? `Diff: ${args.base}..HEAD` : `Diff base: ${args.base}`,
  ]
  if (args.tests === 'affected' && WRITING.includes(stage)) {
    lines.push('Tests: affected')
  }
  // The guard checks each commit of an agent in a pr workflow before the driver can write a record.
  if (scope === 'pr' && syncItems.length && WRITING.includes(stage)) {
    lines.push('Before each commit, in own command, record answer of each item of `.git/work-loop/sync` without '
      + 'staged change yourself: `node <skills>/work-loop/scripts/ledger.js add sync "<target>: <answer>"`. Answer = change '
      + 'or `none: <reason>`. Denial of guard has exact command.')
  }
  if (plan) {
    lines.push(`Plan:\n${JSON.stringify(plan, null, 2)}`)
  }
  const notes = args.resumeNotes || {}
  const note = notes[label] || notes[stage]
  if (note) {
    lines.push(`Resume note: ${note}`)
  }
  return lines.join('\n\n')
}

// Opens the phase of the next stage and keeps its title for the options of its agents, because an agent started
// inside parallel joins the phase given in its options.
let current = null
function enter(title) {
  current = title
  phase(title)
}

// Plan and review run on the review model, at low effort unless the driver passes an effort.
function options(stage, label, schema = SCHEMAS[stage]) {
  const chosen = { label, phase: current, schema, agentType: `loter:stage-${stage}` }
  const reads = ['plan', 'review'].includes(stage)
  const model = (reads ? models.review : models.work) || {}
  if (model.model) {
    chosen.model = model.model
  }
  if (model.effort || reads) {
    chosen.effort = model.effort || 'low'
  }
  return chosen
}

function lastLines(commands) {
  return commands.map((command) => command.lastLine).join('; ')
}

function simplifyProof(simplify) {
  const removed = simplify.cuts.reduce((sum, cut) => sum + cut.linesBefore - cut.linesAfter, 0)
  return simplify.cuts.length
    ? `${removed > 0 ? `-${removed}` : `+${-removed}`} lines, ${simplify.cuts.length} cuts`
    : `none, checked ${simplify.checked}`
}

// The commit guard takes a docs record that starts with `none:` as the reason for a commit without a doc change.
function docsProof(entries) {
  return entries.some((entry) => entry.change)
    ? entries.map((entry) => (entry.change ? `${entry.file} ${entry.change}` : `${entry.file} none: ${entry.none}`)).join(', ')
    : `none: ${entries.map((entry) => `${entry.file}: ${entry.none}`).join(', ')}`
}

// Pairs each sync target with the text of its docs entry. `answer` is empty for a target without an entry or with an
// empty text. Also takes a path that ends with the target because agents often return absolute paths, on Windows with
// backslashes. The longest target that fits counts, and an entry with exactly the target wins.
function syncAnswers(entries) {
  const byLength = [...syncTargets].sort((a, b) => b.length - a.length)
  const targetOf = (file) => byLength.find((target) =>
    `/${file.replace(/\\/g, '/')}`.endsWith(`/${target.replace(/^\//, '')}`))
  return syncTargets.map((target) => {
    const own = entries.filter((entry) => targetOf(entry.file) === target)
    const { change = '', none = '' } = own.find((entry) => entry.file === target) || own[0] || {}
    return { target, answer: change.trim() || (none.trim() && `none: ${none.trim()}`) }
  })
}

function missingSync(entries) {
  return syncAnswers(entries).filter(({ answer }) => !answer).map(({ target }) => target).join(', ')
}

// Keeps the sync answers of a docs pass for the reviewers and, in the commit workflows, for the ledger. `place` heads
// the answers in a pr workflow, where the agents write the records themselves.
function keepSync(entries, place) {
  const answers = syncAnswers(entries).map(({ target, answer }) => `${target}: ${answer}`)
  if (scope !== 'pr') {
    answers.forEach((answer) => record('sync', answer))
  } else if (answers.length) {
    syncReview.push(`${place}:`)
  }
  syncReview.push(...answers.map((answer) => `- ${answer}`))
}

const models = args.models || {}
const series = scope === 'pr' ? args.commits : null

if (scope === 'pr' && !(Array.isArray(series) && series.length)) {
  return stop('start', 'a pr workflow needs the commits of the series')
}
const docs = args.docs || 'repo'
if (!['repo', 'on', 'off'].includes(docs)) {
  return stop('start', `docs ${docs} isn't one of repo, on, off`)
}
if (!Array.isArray(args.ci) || args.ci.length === 0) {
  return stop('start', 'no CI commands to run')
}
if (!(models.review && models.review.model)) {
  return stop('start', 'plan and review agents need the review model by name in models.review.model')
}

// The commit guard ignores the list at docs off too.
const syncItems = docs === 'off' ? [] : args.sync || []
const syncTargets = [...new Set(syncItems.map((item) => item.trim().split(/\s+<-\s+/)[0]))]
const syncLines = syncItems.length
  ? [`Sync items (\`<target>\` or \`<target> <- <trigger>\`):\n${syncItems.map((item) => `- ${item}`).join('\n')}\n`
    + 'Return 1 `docs` entry per item, `file` = its target word for word. Item doesn\'t apply to change: `none` with reason, '
    + 'like `no file was added`. Target isn\'t path, like `docs of other types`: answer says what was checked.']
  : []
// The lines of the `Sync answers:` part of each review prompt.
const syncReview = []

// Without a plan stage the spec is the plan.
let plan = null
if (runs('plan')) {
  enter('Plan')
  plan = await agent(inputs('plan'), options('plan', 'plan'))
  if (!plan) {
    return stop('plan', "the agent didn't return")
  }
  // Build matches the plan entries to the commits by their place in the series.
  const planned = (plan.commits || []).length
  if (scope === 'pr' && planned !== series.length) {
    return stop('plan', `the plan has ${planned} commits and the series ${series.length}`)
  }
  record('plan', `${plan.files.length} files, ${plan.tests.length} tests, ${plan.research.length} sources`)
}

// Without a Harden stage Build makes the doc change, and the reviewers see it too. In a pr workflow each commit gets
// its own doc change. Each commit of a series is built on the commit before it, which needs the Build agent to commit it.
enter('Build')
const buildMakesDocs = docs !== 'off' && (scope === 'pr' || !runs('harden'))
const builds = scope === 'pr' ? series : [{ subject: args.subject }]
for (const [index, commit] of builds.entries()) {
  const label = scope === 'pr' ? `build:${index + 1}` : 'build'
  const place = scope === 'pr' ? `${index + 1}/${builds.length}` : ''
  const which = scope === 'pr' ? `${label}: ` : ''
  const extra = []
  if (scope === 'pr') {
    extra.push(`Build commit ${place}: ${commit.subject}. Commit it with that subject.`)
  }
  if (buildMakesDocs) {
    extra.push(`Docs: ${docs}. ${scope === 'pr' ? 'Each commit of series gets own doc change' : 'Run has no Harden stage'}: also make doc change by "docs" part of "harden", return \`docs\`.`, ...syncLines)
  }
  const built = await agent([inputs('build', plan, label), ...extra].join('\n\n'), options('build', label))
  if (!built) {
    return stop('build', `${which}the agent didn't return`)
  }
  if (!built.assertion.trim()) {
    return stop('build', `${which}no test failed first for the planned reason: ${built.tests.join(', ')}`)
  }
  if (!built.green) {
    return stop('build', `${which}CI commands still fail: ${lastLines(built.commands)}${reasonSuffix(built)}`)
  }
  if (buildMakesDocs && !(built.docs && built.docs.length)) {
    return stop('build', `${which}no docs entry came back`)
  }
  const missing = buildMakesDocs && missingSync(built.docs)
  if (missing) {
    return stop('build', `${which}no docs entry for the sync items: ${missing}`)
  }
  if (scope === 'pr' && !built.commit) {
    return stop('build', `${which}the agent didn't commit`)
  }
  const tag = scope === 'pr' ? `${place} ${built.commit} ` : ''
  record('build', `${tag}fails: ${built.assertion.trim()}; passes: ${lastLines(built.commands)}`)
  if (buildMakesDocs) {
    record('docs', `${scope === 'pr' ? `${place} ` : ''}${docsProof(built.docs)}`)
    keepSync(built.docs, `Commit ${place} ${built.commit}`)
  }
  if (scope === 'pr') {
    hashes.push(built.commit)
  }
}

// The attack runs in an agent of its own, which didn't write the code. The polish agent then works on code that
// passed the new tests. Its docs pass comes after the code, so it runs even when the plan lists no doc.
if (runs('harden')) {
  enter('Harden')
  // The brief has the angle table. A change to a UI also gets its UI rows. The plan adds its own angles.
  const attackLines = [inputs('harden', plan, 'harden:attack'), 'Passes: attack']
  if (args.ui) {
    attackLines.push('UI: yes')
  }
  if (plan && plan.angles.length) {
    attackLines.push(`Angles from the plan:\n${plan.angles.map((angle) => `- ${angle}`).join('\n')}`)
  }
  const attack = await agent(attackLines.join('\n\n'), options('harden', 'harden:attack', SCHEMAS.attack))
  if (!attack) {
    return stop('harden', "the attack agent didn't return")
  }
  if (!attack.green) {
    return stop('harden', `CI commands fail after the attack${reasonSuffix(attack)}`)
  }
  const passes = CONFIG.polish.filter((pass) => pass !== 'docs' || docs !== 'off')
  const polishLines = [inputs('harden', plan, 'harden:polish'), `Passes: ${passes.join(', ')}\nDocs: ${docs}`, ...syncLines]
  const polished = await agent(polishLines.join('\n\n'), options('harden', 'harden:polish', SCHEMAS.polish))
  if (!polished) {
    return stop('harden', "the polish agent didn't return")
  }
  if (!polished.green) {
    return stop('harden', `CI commands fail after the polish${reasonSuffix(polished)}`)
  }
  if (passes.includes('simplify') && !polished.simplify) {
    return stop('harden', 'the simplify pass returned nothing')
  }
  if (passes.includes('docs') && polished.docs.length === 0) {
    return stop('harden', 'the docs pass returned no entry')
  }
  const missing = missingSync(polished.docs)
  if (missing) {
    return stop('harden', `the docs pass returned no entry for the sync items: ${missing}`)
  }
  const { style } = polished
  record('harden', [
    `+${attack.testsAdded} tests, ${attack.bugsFixed.length} bugs fixed, ${attack.survived.length} attacks survived`,
    ...(passes.includes('simplify') ? [simplifyProof(polished.simplify)] : []),
    `format ${style.format}, lint ${style.lint}, brief ${style.brief.passed}/${style.brief.total}, sibling ${style.siblings.length} files`,
  ].join('; '))
  if (passes.includes('docs')) {
    record('docs', docsProof(polished.docs))
    keepSync(polished.docs, 'Docs pass')
  }
}

enter('Review')
const answerLines = syncReview.length ? [`Sync answers:\n${syncReview.join('\n')}`] : []
const reviews = await parallel(CONFIG.lenses.map((lens) => () =>
  agent([inputs('review', plan, `review:${lens}`), ...answerLines, `Lens: ${lens}`].join('\n\n'),
    options('review', `review:${lens}`))))
if (reviews.some((review) => !review)) {
  return stop('review', "a review agent didn't return")
}
const findings = reviews.flatMap((review) => review.findings)
const aboveNit = findings.filter((finding) => finding.severity !== 'nit')
nits = findings.filter((finding) => finding.severity === 'nit')
record('review', `${findings.length} findings, ${aboveNit.length} above nit`)

// Fix with nothing to do doesn't start an agent and gets a skip record with the reason instead.
if (aboveNit.length === 0) {
  record('skip', 'fix: no findings')
} else {
  enter('Fix')
  const fixPrompt = `${inputs('fix', plan)}\n\nFindings:\n${JSON.stringify(aboveNit, null, 2)}`
  const fixed = await agent(fixPrompt, options('fix', 'fix'))
  if (!fixed) {
    return stop('fix', "the agent didn't return")
  }
  if (!fixed.green) {
    return stop('fix', `CI commands fail after the fixes${reasonSuffix(fixed)}`)
  }
  const judged = fixed.fixed.length + fixed.rebutted.length
  if (judged < aboveNit.length) {
    return stop('fix', `only ${judged} of ${aboveNit.length} findings came back as fixed or rebutted`)
  }
  record('fix', `${fixed.fixed.length} fixed, ${fixed.rebutted.length} rebutted`)
}

return result({ status: 'done' })
