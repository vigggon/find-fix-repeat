// Runs workflow.js with stand-in agents: node tests/workflow_dry_run.mjs
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'

const source = readFileSync(new URL('../skills/find-fix-repeat/workflow.js', import.meta.url), 'utf8').replace('export const meta', 'const meta')
const run = new (Object.getPrototypeOf(async () => {}).constructor)('args', 'agent', 'pipeline', source)

const prompts = []
const agent = async (prompt, opts) => {
  prompts.push({ prompt, ...opts })
  if (opts.phase === 'Fix') return 'fixed'
  return { high: 0, medium: opts.label.endsWith(':clean') ? 0 : 1, low: opts.label.endsWith(':clean') ? 0 : 2, report: 'it breaks', covered: ['a-1'] }
}
const pipeline = (items, ...stages) =>
  Promise.all(items.map(async (item, i) => {
    let value = item
    for (const stage of stages) value = await stage(value, item, i)
    return value
  }))

const out = await run(
  {
    round: 3, repo: '/repo', head: 'abc123', coverageDir: '/repo/.find-fix-repeat',
    summary: 'Round 2 fixed the totals.',
    testers: [{ name: 'clean', area: 'invoices', persona: 'a bookkeeper, then an auditor' }, { name: 'accounts', area: 'sign-in', persona: 'an attacker' }],
    ids: [{ label: 'migration', start: 100, size: 5 }],
  },
  agent,
  pipeline,
)
assert.equal(out[0].bugs, 0)
assert.equal(out[0].branch, undefined)
assert.deepEqual([out[1].bugs, out[1].high, out[1].medium, out[1].low], [3, 0, 1, 2])
assert.match(prompts[0].prompt, /high = .*data loss/)
assert.match(prompts[0].prompt, /medium = /)
assert.match(prompts[0].prompt, /low = /)
assert.equal(out[1].branch, 'qa3-slot-2')
assert.equal(prompts.filter((p) => p.phase === 'Fix').length, 1)
assert.match(prompts.find((p) => p.phase === 'Fix').prompt, /migration 105\.\.109/)
assert.match(prompts[0].prompt, /\.find-fix-repeat\/round-3\/clean\.md/)
assert.match(prompts[0].prompt, /never a shared, staging or production system/)
assert.equal(out[1].report, 'it breaks')
assert.match(prompts[0].prompt, /Your area: invoices/)
assert.match(prompts[0].prompt, /this round, one after another: a bookkeeper, then an auditor/)
assert.match(prompts[0].prompt, /a fix can break its neighbour/)
await assert.rejects(run({ round: 4, repo: '/repo', head: 'a', coverageDir: '/c', testers: [{ name: 'x', area: 'y' }] }, agent, pipeline), /persona written for round 4/)

const fix = prompts.find((p) => p.phase === 'Fix').prompt
assert.match(fix, /\/repo\/\.claude\/worktrees\/qa-slot-2/)
assert.match(fix, /no installed packages/)
assert.match(fix, /accepted-defects\.md/)
assert.match(prompts[0].prompt, /read the code of your area/)
assert.match(prompts[0].prompt, /accepted-defects\.md/)
for (const prompt of [prompts[0].prompt, fix]) assert.match(prompt, /listens on 127\.0\.0\.1 only/)
prompts.length = 0
const small = { round: 1, repo: '/repo', head: 'a', coverageDir: '/c', worktrees: '/elsewhere', summary: 'A mail tool.', testers: [{ name: 'accounts', area: 'y', persona: 'z' }] }
await run(small, agent, pipeline)
assert.doesNotMatch(prompts[0].prompt, /fixes of the last round/)
assert.match(prompts[1].prompt, /\/elsewhere\/qa-slot-1/)

// The same prompts for tools without a Workflow tool.
const folder = mkdtempSync(join(tmpdir(), 'ffr-'))
writeFileSync(join(folder, 'args.json'), JSON.stringify(small))
writeFileSync(join(folder, 'report.txt'), 'the total is wrong')
const print = (...more) => execFileSync(process.execPath, [script, join(folder, 'args.json'), ...more], { encoding: 'utf8' })
const script = fileURLToPath(new URL('../skills/find-fix-repeat/scripts/prompts.mjs', import.meta.url))
assert.equal(print('accounts').trim(), prompts[0].prompt.trim())
assert.match(print('fix', '2', join(folder, 'report.txt')), /qa-slot-2[\s\S]*the total is wrong/)
assert.throws(() => print('nobody'))
rmSync(folder, { recursive: true })
console.log('workflow dry run: ok')
