// Prints the prompts of workflow.js, for tools that cannot run a workflow:
//   node prompts.mjs args.json <tester name>            the prompt of that tester
//   node prompts.mjs args.json fix <slot> report.txt    the prompt of the fixer in that slot (1, 2, ...)
// args.json holds the inputs that workflow.js describes at its top.
import { readFileSync } from 'node:fs'

const [file, name, slot, reportFile] = process.argv.slice(2)
if (!name || (name === 'fix' && (!(Number(slot) >= 1) || !reportFile))) {
  console.error('usage: node prompts.mjs args.json <tester name> | node prompts.mjs args.json fix <slot> report.txt')
  process.exit(2)
}
const args = JSON.parse(readFileSync(file, 'utf8'))
const source = readFileSync(new URL('../workflow.js', import.meta.url), 'utf8').replace('export const meta', 'const meta')
const run = new (Object.getPrototypeOf(async () => {}).constructor)('args', 'agent', 'pipeline', source)

const index = name === 'fix' ? Number(slot) - 1 : args.testers.findIndex((t) => t.name === name)
if (index < 0) {
  console.error(`no tester ${name}; there are: ${args.testers.map((t) => t.name).join(', ')}`)
  process.exit(1)
}
const found = name === 'fix' ? { high: 0, medium: 0, low: 1, covered: [], report: readFileSync(reportFile, 'utf8') } : null
await run(args, async (prompt, { phase }) => {
  if (phase === (found ? 'Fix' : 'QA')) console.log(prompt)
  return found
}, async (testers, test, fix) => {
  const tester = testers[index] ?? testers[0]
  return found ? fix(found, tester, index) : test(tester)
})
