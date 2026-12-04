export const meta = {
  name: 'commit-cycle',
  description: 'Run the agent stages of 1 work-loop commit of size M or L and return their ledger records',
  whenToUse: 'A work-loop commit of size M or L. The driver runs the slice plan, state check, verify, gate and record itself. S and trivial commits go by hand.',
  phases: [
    { title: 'Plan', detail: 'research and plan the commit' },
    { title: 'Build', detail: 'failing tests, then the least code that passes' },
    { title: 'Attack', detail: 'tests that try to break the change' },
    { title: 'Docs', detail: 'the docs the repo wants in the same commit' },
    { title: 'Review', detail: 'read-only review lenses, then a fix round' },
    { title: 'Polish', detail: 'simplify and house style' },
  ],
}

// args: subject, size (M or L), docs (the docs knob: repo, on or off), spec, houseBrief, briefs (path of stage-briefs.md),
// ci (commands), base, models ({review, work}, each {model, effort}) and resumeNotes ({<stage>: note} for each stage that stopped).
// Returns {status, records, nits} plus {stage, reason} on a stop. The driver shows the nits in the gate.
// The script can't write files, so the driver writes each record to the ledger.

// The agent stages of each size in order, as in the table of references/stages.md.
const STAGES = {
  M: ['plan', 'red', 'implement', 'adversarial', 'docs', 'review', 'fix'],
  L: ['plan', 'red', 'implement', 'adversarial', 'docs', 'review', 'fix', 'simplify', 'style'],
}
const LENSES = { M: ['all'], L: ['correctness', 'design', 'tests', 'prose'] }

const text = { type: 'string' }
const flag = { type: 'boolean' }
const count = { type: 'integer', minimum: 0 }
const list = (items) => ({ type: 'array', items })
const filled = (items) => ({ ...list(items), minItems: 1 })
const object = (properties, required = Object.keys(properties)) => ({ type: 'object', properties, required })

const SCHEMAS = {
  plan: object({
    files: list(text),
    publicShape: text,
    tests: list(object({ name: text, pins: text })),
    risks: list(text),
    docs: list(text),
    research: filled(object({ source: text, date: text, finding: text })),
  }),
  red: object({ command: text, tests: list(text), assertion: text }),
  implement: object({ green: flag, commands: filled(object({ command: text, lastLine: text })), staged: list(text) }),
  adversarial: object({ testsAdded: count, bugsFixed: list(object({ test: text, fix: text })), green: flag }),
  docs: object({
    docs: filled({
      ...object({ file: text, change: text, none: text }, ['file']),
      anyOf: [{ required: ['change'] }, { required: ['none'] }],
    }),
  }),
  review: object({
    verdict: text,
    findings: list(object({ severity: { enum: ['bug', 'design', 'prose', 'nit'] }, location: text, finding: text, trigger: text })),
  }),
  fix: object({ fixed: list(object({ finding: text, change: text })), rebutted: list(object({ finding: text, why: text })), green: flag }),
  simplify: object({ cuts: list(object({ what: text, linesBefore: count, linesAfter: count })), checked: text, green: flag }),
  style: object({ format: count, lint: count, brief: object({ passed: count, total: count }), siblings: list(text), green: flag }),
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
  return STAGES[args.size].includes(stage)
}

function inputs(stage, plan) {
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
  const note = args.resumeNotes && args.resumeNotes[stage]
  if (note) {
    lines.push(`Resume note: ${note}`)
  }
  return lines.join('\n\n')
}

// Plan and review run on the review model, at low effort unless the driver passes an effort.
function options(stage, label, phaseTitle) {
  const chosen = { label, phase: phaseTitle, schema: SCHEMAS[stage], agentType: `work-loop:stage-${stage}` }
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

const models = args.models || {}

if (!Object.hasOwn(STAGES, args.size)) {
  return stop('start', `size ${args.size} doesn't run the commit cycle. Only M and L do, S and trivial go by hand`)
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

phase('Plan')
const plan = await agent(inputs('plan'), options('plan', 'plan', 'Plan'))
if (!plan) {
  return stop('plan', "the agent didn't return")
}
record('plan', `${plan.files.length} files, ${plan.tests.length} tests, ${plan.research.length} sources`)

phase('Build')
const red = await agent(inputs('red', plan), options('red', 'red', 'Build'))
if (!red) {
  return stop('red', "the agent didn't return")
}
if (!red.assertion.trim()) {
  return stop('red', `no test failed for the planned reason: ${red.tests.join(', ')}`)
}
record('red', red.assertion.trim())

const implemented = await agent(inputs('implement', plan), options('implement', 'implement', 'Build'))
if (!implemented) {
  return stop('implement', "the agent didn't return")
}
if (!implemented.green) {
  return stop('implement', `CI commands still fail: ${lastLines(implemented.commands)}`)
}
record('green', lastLines(implemented.commands))

phase('Attack')
const attacked = await agent(inputs('adversarial', plan), options('adversarial', 'adversarial', 'Attack'))
if (!attacked) {
  return stop('adversarial', "the agent didn't return")
}
if (!attacked.green) {
  return stop('adversarial', 'CI commands fail after the new tests')
}
record('adv', `+${attacked.testsAdded} tests, ${attacked.bugsFixed.length} bugs fixed`)

// A stage with nothing to do starts no agent and gets a `skip` record with the reason instead.
// The plan comes before any code, so only at docs repo does its empty docs list skip the stage. At docs on the agent
// always runs and returns a change or a reason.
if (runs('docs') && docs === 'off') {
  record('skip', 'docs: docs off')
} else if (runs('docs') && docs === 'repo' && plan.docs.length === 0) {
  record('skip', 'docs: no doc affected')
} else if (runs('docs')) {
  phase('Docs')
  const documented = await agent(inputs('docs', plan), options('docs', 'docs', 'Docs'))
  if (!documented) {
    return stop('docs', "the agent didn't return")
  }
  // The commit guard takes a docs record that starts with `none:` as the reason for a commit without a doc change.
  const changed = documented.docs.some((doc) => doc.change)
  record('docs', changed
    ? documented.docs.map((doc) => (doc.change ? `${doc.file} ${doc.change}` : `${doc.file} none: ${doc.none}`)).join(', ')
    : `none: ${documented.docs.map((doc) => `${doc.file}: ${doc.none}`).join(', ')}`)
}

phase('Review')
const reviews = await parallel(LENSES[args.size].map((lens) => () =>
  agent(`${inputs('review', plan)}\n\nLens: ${lens}`, options('review', `review:${lens}`, 'Review'))))
if (reviews.some((review) => !review)) {
  return stop('review', "a review agent didn't return")
}
const findings = reviews.flatMap((review) => review.findings)
const aboveNit = findings.filter((finding) => finding.severity !== 'nit')
nits = findings.filter((finding) => finding.severity === 'nit')
record('review', `${findings.length} findings, ${aboveNit.length} above nit`)

if (aboveNit.length === 0) {
  record('skip', 'fix: no findings')
} else {
  const fixPrompt = `${inputs('fix', plan)}\n\nFindings:\n${JSON.stringify(aboveNit, null, 2)}`
  const fixed = await agent(fixPrompt, options('fix', 'fix', 'Review'))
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

if (runs('simplify')) {
  phase('Polish')
  const simplified = await agent(inputs('simplify', plan), options('simplify', 'simplify', 'Polish'))
  if (!simplified) {
    return stop('simplify', "the agent didn't return")
  }
  if (!simplified.green) {
    return stop('simplify', 'CI commands fail after the cuts')
  }
  const removed = simplified.cuts.reduce((sum, cut) => sum + cut.linesBefore - cut.linesAfter, 0)
  record('simplify', simplified.cuts.length
    ? `${removed > 0 ? `-${removed}` : `+${-removed}`} lines, ${simplified.cuts.length} cuts`
    : `none, checked ${simplified.checked}`)

  const styled = await agent(inputs('style', plan), options('style', 'style', 'Polish'))
  if (!styled) {
    return stop('style', "the agent didn't return")
  }
  if (!styled.green) {
    return stop('style', 'CI commands fail after formatting')
  }
  record('style', `format ${styled.format}, lint ${styled.lint}, brief ${styled.brief.passed}/${styled.brief.total}, sibling ${styled.siblings.length} files`)
}

return { status: 'done', records, nits }
