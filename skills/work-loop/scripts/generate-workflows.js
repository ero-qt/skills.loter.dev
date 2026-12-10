#!/usr/bin/env node
// Writes the workflow scripts of work-loop, 1 per size and scope, into ../workflows. A workflow script can't import
// and its `meta` has to be a literal, so each script gets its own meta block and config, then the shared body of
// workflow-body.js word for word.
//
// Usage: node generate-workflows.js [folder]            writes the scripts
//        node generate-workflows.js --check [folder]    exits 1 when a script is missing, differs from what it would
//                                                       write or sits next to a file it doesn't write
//        node generate-workflows.js --json              prints the workflows with their meta and config, for the tests
// The folder defaults to ../workflows.

const fs = require('fs')
const path = require('path')

const BODY = path.join(__dirname, 'workflow-body.js')
const DEFAULT_FOLDER = path.join(__dirname, '..', 'workflows')

const ONE_LENS = ['all']
const FOUR_LENSES = ['correctness', 'design', 'tests', 'prose']
const BUILD = 'the failing tests first, then the least code that passes'
const FIX = 'fix or rebut each finding above nit'

// Each phase detail is written for its workflow, so the card of a run shows what that run does.
const WORKFLOWS = [
  {
    name: 'commit-s',
    description: 'Run Build, 1 review and Fix for 1 work-loop commit of size S and return their ledger records',
    whenToUse: 'A work-loop commit of size S at scope commit. The driver runs the slice plan, state check, verify, gate and record itself.',
    config: { scope: 'commit', size: 'S', stages: ['build', 'review', 'fix'], lenses: ONE_LENS, polish: [] },
    details: {
      build: `${BUILD}, and the doc change`,
      review: 'read-only review through the whole checklist',
      fix: FIX,
    },
  },
  {
    name: 'commit-m',
    description: 'Run Build, Harden, 1 review and Fix for 1 work-loop commit of size M and return their ledger records',
    whenToUse: 'A work-loop commit of size M at scope commit. The driver runs the slice plan, state check, verify, gate and record itself.',
    config: { scope: 'commit', size: 'M', stages: ['build', 'harden', 'review', 'fix'], lenses: ONE_LENS, polish: ['style', 'docs'] },
    details: {
      build: BUILD,
      harden: 'attack the tests, then house style and docs in 1 pass',
      review: 'read-only review through the whole checklist',
      fix: FIX,
    },
  },
  {
    name: 'commit-l',
    description: 'Run Plan, Build, Harden, 4 reviews and Fix for 1 work-loop commit of size L and return their ledger records',
    whenToUse: 'A work-loop commit of size L at scope commit. The driver runs the slice plan, state check, verify, gate and record itself.',
    config: { scope: 'commit', size: 'L', stages: ['plan', 'build', 'harden', 'review', 'fix'], lenses: FOUR_LENSES, polish: ['simplify', 'style', 'docs'] },
    details: {
      plan: 'research and plan the commit in depth',
      build: BUILD,
      harden: 'attack the tests, then simplify, house style and docs in 1 pass',
      review: '4 read-only review lenses at the same time',
      fix: FIX,
    },
  },
  {
    name: 'pr-m',
    description: 'Run Plan, 1 Build per commit, Harden, 1 review and Fix for the commit series of a work-loop PR and return their ledger records',
    whenToUse: 'The commit series of a whole work-loop PR at scope pr whose largest commit is S or M. The driver runs the slice plan, state check, verify, gate and record itself.',
    config: { scope: 'pr', size: 'M', stages: ['plan', 'build', 'harden', 'review', 'fix'], lenses: ONE_LENS, polish: ['style', 'docs'] },
    details: {
      plan: 'research and plan each commit of the series',
      build: `${BUILD}, the doc change and the commit, for each commit`,
      harden: 'attack the tests, then house style and docs in 1 pass, as fixups',
      review: 'read-only review of the whole branch through the whole checklist',
      fix: `${FIX}, as fixups`,
    },
  },
  {
    name: 'pr-l',
    description: 'Run Plan, 1 Build per commit, Harden, 4 reviews and Fix for the commit series of a work-loop PR and return their ledger records',
    whenToUse: 'The commit series of a whole work-loop PR at scope pr whose largest commit is L. The driver runs the slice plan, state check, verify, gate and record itself.',
    config: { scope: 'pr', size: 'L', stages: ['plan', 'build', 'harden', 'review', 'fix'], lenses: FOUR_LENSES, polish: ['simplify', 'style', 'docs'] },
    details: {
      plan: 'research and plan each commit of the series in depth',
      build: `${BUILD}, the doc change and the commit, for each commit`,
      harden: 'attack the tests, then simplify, house style and docs in 1 pass, as fixups',
      review: '4 read-only review lenses on the whole branch at the same time',
      fix: `${FIX}, as fixups`,
    },
  },
]

function quote(value) {
  return `'${value.replace(/\\/g, '\\\\').replace(/'/g, "\\'")}'`
}

function array(values) {
  return `[${values.map(quote).join(', ')}]`
}

function title(stage) {
  return stage[0].toUpperCase() + stage.slice(1)
}

function phases(workflow) {
  return workflow.config.stages.map((stage) => ({ title: title(stage), detail: workflow.details[stage] }))
}

function script(workflow, body) {
  const { config } = workflow
  return [
    'export const meta = {',
    `  name: ${quote(workflow.name)},`,
    `  description: ${quote(workflow.description)},`,
    `  whenToUse: ${quote(workflow.whenToUse)},`,
    '  phases: [',
    ...phases(workflow).map((phase) => `    { title: ${quote(phase.title)}, detail: ${quote(phase.detail)} },`),
    '  ],',
    '}',
    '',
    '// Generated from scripts/workflow-body.js by scripts/generate-workflows.js. Change those, then run the generator.',
    '',
    'const CONFIG = {',
    `  scope: ${quote(config.scope)},`,
    `  size: ${quote(config.size)},`,
    `  stages: ${array(config.stages)},`,
    `  lenses: ${array(config.lenses)},`,
    `  polish: ${array(config.polish)},`,
    '}',
    '',
    body,
  ].join('\n')
}

function generated() {
  const body = fs.readFileSync(BODY, 'utf8').replace(/\r\n/g, '\n')
  return new Map(WORKFLOWS.map((workflow) => [`${workflow.name}.js`, script(workflow, body)]))
}

function check(folder) {
  const expected = generated()
  const present = fs.existsSync(folder) ? fs.readdirSync(folder) : []
  const problems = []
  for (const [file, content] of expected) {
    const target = path.join(folder, file)
    if (!fs.existsSync(target)) {
      problems.push(`${file} is missing`)
    } else if (fs.readFileSync(target, 'utf8').replace(/\r\n/g, '\n') !== content) {
      problems.push(`${file} differs from the generated script`)
    }
  }
  for (const file of present.filter((name) => !expected.has(name))) {
    problems.push(`${file} isn't a generated workflow`)
  }
  for (const problem of problems) {
    console.error(problem)
  }
  if (problems.length) {
    console.error('Run node skills/work-loop/scripts/generate-workflows.js to write the scripts again.')
    process.exit(1)
  }
}

const options = process.argv.slice(2).filter((arg) => arg.startsWith('--'))
const [folder = DEFAULT_FOLDER] = process.argv.slice(2).filter((arg) => !arg.startsWith('--'))
const [mode] = options
if (options.length > 1) {
  console.error(`expected 1 option, got ${options.join(' ')}`)
  process.exit(2)
} else if (mode === '--check') {
  check(folder)
} else if (mode === '--json') {
  const listed = WORKFLOWS.map((workflow) => ({
    file: `${workflow.name}.js`,
    meta: { name: workflow.name, description: workflow.description, whenToUse: workflow.whenToUse, phases: phases(workflow) },
    config: workflow.config,
  }))
  console.log(JSON.stringify(listed, null, 2))
} else if (mode === undefined) {
  fs.mkdirSync(folder, { recursive: true })
  for (const [file, content] of generated()) {
    fs.writeFileSync(path.join(folder, file), content)
  }
} else {
  console.error(`unknown option ${mode}, expected --check or --json`)
  process.exit(2)
}
