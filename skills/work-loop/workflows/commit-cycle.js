export const meta = {
  name: 'commit-cycle',
  description: 'Run the agent stages of 1 work-loop commit of size S, M or L and return their ledger records',
  whenToUse: 'A work-loop commit of size S, M or L. The driver runs the slice plan, state check, verify, gate and record itself. Trivial work goes by hand.',
  phases: [
    { title: 'Plan', detail: 'research and plan the commit' },
    { title: 'Build', detail: 'the failing tests first, then the least code that passes' },
    { title: 'Harden', detail: 'attack the tests, then simplify for L, house style and docs in 1 pass' },
    { title: 'Review', detail: 'read-only review lenses at the same time' },
    { title: 'Fix', detail: 'fix or rebut each finding above nit' },
  ],
}

// args: subject, size (S, M or L), docs (the docs knob: repo, on or off), skip ({<stage>: reason} for each stage the
// user or the driver drops by choice), spec, houseBrief, briefs (path of stage-briefs.md), ci (commands), base, ui (true
// when the change touches a UI), models ({review, work}, each {model, effort}) and resumeNotes ({<label or stage>: note}
// for each agent that stopped).
// Returns {status, records, nits} plus {stage, reason} on a stop. The driver shows the nits in the gate.
// The script can't write files, so the driver writes each record to the ledger.

// The agent stages of each size in order, as in the table of references/stages.md.
const STAGES = {
  S: ['build', 'review', 'fix'],
  M: ['plan', 'build', 'harden', 'review', 'fix'],
  L: ['plan', 'build', 'harden', 'review', 'fix'],
}
const LENSES = { S: ['all'], M: ['all'], L: ['correctness', 'design', 'tests', 'prose'] }
// The passes of the polish agent of Harden in order, as in its brief. The docs pass is left out at docs off.
const POLISH = { M: ['style', 'docs'], L: ['simplify', 'style', 'docs'] }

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
  }),
  build: object({
    command: text,
    tests: list(text),
    assertion: text,
    green: flag,
    commands: filled(object({ command: text, lastLine: text })),
    staged: list(text),
    docs: list(docEntry),
  }, ['command', 'tests', 'assertion', 'green', 'commands', 'staged']),
  attack: object({
    testsAdded: count,
    bugsFixed: list(object({ test: text, fix: text })),
    survived: list(text),
    green: flag,
  }),
  polish: object({
    simplify: object({ cuts: list(object({ what: text, linesBefore: count, linesAfter: count })), checked: text }),
    style: object({ format: count, lint: count, brief: object({ passed: count, total: count }), siblings: list(text) }),
    docs: list(docEntry),
    green: flag,
  }, ['style', 'docs', 'green']),
  review: object({
    verdict: text,
    findings: list(object({ severity: { enum: ['bug', 'design', 'prose', 'nit'] }, location: text, finding: text, trigger: text })),
  }),
  fix: object({ fixed: list(object({ finding: text, change: text })), rebutted: list(object({ finding: text, why: text })), green: flag }),
}

const records = []
let nits = []

function stop(stage, reason) {
  log(`stopped at ${stage}: ${reason}`)
  return { status: 'stopped', stage, reason, records, nits }
}

function record(stage, proof) {
  records.push({ stage, proof })
}

function runs(stage) {
  return STAGES[args.size].includes(stage) && !Object.hasOwn(skip, stage)
}

// A stage dropped by choice starts no agent and gets a `skip` record with the reason the driver passed.
function recordDropped(stage) {
  if (Object.hasOwn(skip, stage)) {
    record('skip', `${stage}: ${skip[stage]}`)
  }
}


// A note keyed by the label reaches 1 agent, like the polish agent of Harden. A note keyed by the stage reaches every
// agent of that stage.
function inputs(stage, plan, label = stage) {
  const lines = [
    `Stage: ${stage}. Follow the "Every stage" and "${stage}" sections of ${args.briefs}.`,
    `Commit: ${args.subject} (size ${args.size})`,
    `Spec: ${args.spec}`,
    `House brief: ${args.houseBrief}`,
    `CI commands:\n${args.ci.map((command) => `- ${command}`).join('\n')}`,
    `Diff base: ${args.base}`,
  ]
  if (plan) {
    lines.push(`Plan:\n${typeof plan === 'string' ? plan : JSON.stringify(plan, null, 2)}`)
  }
  const notes = args.resumeNotes || {}
  const note = notes[label] || notes[stage]
  if (note) {
    lines.push(`Resume note: ${note}`)
  }
  return lines.join('\n\n')
}

// Each stage runs in the phase of the same name, like `harden` in `Harden`. Plan and review run on the review model,
// at low effort unless the driver passes an effort.
function options(stage, label, schema = SCHEMAS[stage]) {
  const chosen = { label, phase: stage[0].toUpperCase() + stage.slice(1), schema, agentType: `work-loop:stage-${stage}` }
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

const models = args.models || {}
const skip = args.skip || {}

if (!Object.hasOwn(STAGES, args.size)) {
  return stop('start', `size ${args.size} doesn't run the commit cycle. Only S, M and L do, trivial work goes by hand`)
}
if (Object.hasOwn(skip, 'build')) {
  return stop('start', "build can't be dropped, because nothing would be left to review")
}
const outside = Object.keys(skip).filter((stage) => !STAGES[args.size].includes(stage))
if (outside.length) {
  return stop('start', `skip names ${outside.join(', ')}, which size ${args.size} doesn't run`)
}
const docs = args.docs || 'repo'
if (!['repo', 'on', 'off'].includes(docs)) {
  return stop('start', `docs ${docs} isn't one of repo, on, off`)
}
if (!Array.isArray(args.ci) || args.ci.length === 0) {
  return stop('start', 'no CI commands to run')
}
if ((runs('plan') || runs('review')) && !(models.review && models.review.model)) {
  return stop('start', 'plan and review agents need the review model by name in models.review.model')
}

// Without a plan stage the spec is the plan.
let plan = null
if (runs('plan')) {
  phase('Plan')
  plan = await agent(inputs('plan'), options('plan', 'plan'))
  if (!plan) {
    return stop('plan', "the agent didn't return")
  }
  record('plan', `${plan.files.length} files, ${plan.tests.length} tests, ${plan.research.length} sources`)
} else {
  recordDropped('plan')
}

// Without a Harden stage Build makes the doc change, so the reviewers see it too.
phase('Build')
const buildMakesDocs = !runs('harden') && docs !== 'off'
const buildPrompt = buildMakesDocs
  ? `${inputs('build', plan)}\n\nDocs: ${docs}. This run has no Harden stage, so also make the doc change by the "docs" part of the "harden" section and return \`docs\`.`
  : inputs('build', plan)
const built = await agent(buildPrompt, options('build', 'build'))
if (!built) {
  return stop('build', "the agent didn't return")
}
if (!built.assertion.trim()) {
  return stop('build', `no test failed first for the planned reason: ${built.tests.join(', ')}`)
}
if (!built.green) {
  return stop('build', `CI commands still fail: ${lastLines(built.commands)}`)
}
if (buildMakesDocs && !(built.docs && built.docs.length)) {
  return stop('build', 'no docs entry came back')
}
record('build', `fails: ${built.assertion.trim()}; passes: ${lastLines(built.commands)}`)
if (buildMakesDocs) {
  record('docs', docsProof(built.docs))
}

// The attack runs in an agent of its own, which didn't write the code. The polish agent then works on code that
// passed the new tests. Its docs pass comes after the code, so it runs even when the plan lists no doc.
if (runs('harden')) {
  phase('Harden')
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
    return stop('harden', 'CI commands fail after the attack')
  }
  const passes = POLISH[args.size].filter((pass) => pass !== 'docs' || docs !== 'off')
  const polished = await agent(`${inputs('harden', plan, 'harden:polish')}\n\nPasses: ${passes.join(', ')}\nDocs: ${docs}`,
    options('harden', 'harden:polish', SCHEMAS.polish))
  if (!polished) {
    return stop('harden', "the polish agent didn't return")
  }
  if (!polished.green) {
    return stop('harden', 'CI commands fail after the polish')
  }
  if (passes.includes('simplify') && !polished.simplify) {
    return stop('harden', 'the simplify pass returned nothing')
  }
  if (passes.includes('docs') && polished.docs.length === 0) {
    return stop('harden', 'the docs pass returned no entry')
  }
  const { style } = polished
  record('harden', [
    `+${attack.testsAdded} tests, ${attack.bugsFixed.length} bugs fixed, ${attack.survived.length} attacks survived`,
    ...(passes.includes('simplify') ? [simplifyProof(polished.simplify)] : []),
    `format ${style.format}, lint ${style.lint}, brief ${style.brief.passed}/${style.brief.total}, sibling ${style.siblings.length} files`,
  ].join('; '))
  if (passes.includes('docs')) {
    record('docs', docsProof(polished.docs))
  }
} else {
  recordDropped('harden')
}

let aboveNit = []
if (runs('review')) {
  phase('Review')
  const reviews = await parallel(LENSES[args.size].map((lens) => () =>
    agent(`${inputs('review', plan)}\n\nLens: ${lens}`, options('review', `review:${lens}`))))
  if (reviews.some((review) => !review)) {
    return stop('review', "a review agent didn't return")
  }
  const findings = reviews.flatMap((review) => review.findings)
  aboveNit = findings.filter((finding) => finding.severity !== 'nit')
  nits = findings.filter((finding) => finding.severity === 'nit')
  record('review', `${findings.length} findings, ${aboveNit.length} above nit`)
} else {
  recordDropped('review')
}

// A stage with nothing to do starts no agent and gets a `skip` record with the reason instead.
if (!runs('fix')) {
  recordDropped('fix')
} else if (!runs('review')) {
  record('skip', 'fix: no review')
} else if (aboveNit.length === 0) {
  record('skip', 'fix: no findings')
} else {
  phase('Fix')
  const fixPrompt = `${inputs('fix', plan)}\n\nFindings:\n${JSON.stringify(aboveNit, null, 2)}`
  const fixed = await agent(fixPrompt, options('fix', 'fix'))
  if (!fixed) {
    return stop('fix', "the agent didn't return")
  }
  if (!fixed.green) {
    return stop('fix', 'CI commands fail after the fixes')
  }
  const judged = fixed.fixed.length + fixed.rebutted.length
  if (judged < aboveNit.length) {
    return stop('fix', `only ${judged} of ${aboveNit.length} findings came back as fixed or rebutted`)
  }
  record('fix', `${fixed.fixed.length} fixed, ${fixed.rebutted.length} rebutted`)
}

return { status: 'done', records, nits }
