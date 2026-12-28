export const meta = {
  name: 'find-fix-repeat',
  description: 'QA testers in parallel; each report with bugs goes straight to a fixer in a persistent worktree',
  phases: [{ title: 'QA' }, { title: 'Fix' }],
}

// args:
//   round        number
//   repo         absolute path of the repository
//   head         commit the round tests and fixes start from
//   summary      what the last round found and fixed, and the commits of the fixes (kept short); in round 1 what the product is
//   testers      [{ name, area, persona }]  `name` matches the tester names in the coverage list; `area` stays the same in every
//                round; `persona` is new in every round: two or three people, one after another, and what each of them does
//   testerNotes  how to start an isolated instance, seed it, accounts, what to read, what is out of bounds
//   fixerNotes   conventions: where accepted defects go, which checks to run, how to commit
//   ids          [{ label, start, size }]  reserved number ranges, e.g. { label: 'migration', start: 120, size: 5 }
//   coverageDir  absolute path of the coverage folder (holds round-<n>/<tester>.md and accepted-defects.md)
//   worktrees    absolute path of the folder for the fixers' worktrees (default: <repo>/.claude/worktrees)

const { round, repo, head, summary = '', testers, testerNotes = '', fixerNotes = '', ids = [], coverageDir, worktrees = `${repo}/.claude/worktrees` } = args

for (const t of testers) if (!t.area || !t.persona) throw new Error(`tester ${t.name} needs an area and a persona written for round ${round}`)

const localOnly = `This computer belongs to a person who is working on it. Every server you start, also a mock or a test server, listens on 127.0.0.1 only, never on 0.0.0.0 or all addresses (for Docker: -p 127.0.0.1:<port>:<port>): otherwise the firewall asks them a question each time, and the test instance is open to the network. If a program cannot be told where to listen, start it from the same file path every time, not from a new copy. Start builds, servers and browsers at low priority where the system allows it.`

const testerPrompt = (t) => `You are a QA tester. Your area: ${t.area}

Who you are this round, one after another: ${t.persona}

Repository ${repo}, commit ${head}. Round ${round}. ${summary}
${summary && round > 1 ? 'Look first at the fixes of the last round in your area and at what stands beside them: a fix can break its neighbour.\n' : ''}
Use the running product as each of these people would. Work only against the instance you start yourself on disposable data, never a shared, staging or production system. If others may change this checkout while you run, use your own worktree of that commit. Predict what each action should do before doing it. Do not edit, commit or push anything.
${localOnly}
${testerNotes}

Coverage: read ${coverageDir}/round-${round}/${t.name}.md first. Work through those items in order, as the people above, before exploring freely, and spend at least two thirds of your effort on them. An item counts as covered only if you exercised it in the running product, never by reading code. List in "covered" the ids you exercised, only those.

After that, read the code of your area for what none of these people ran into: input nobody checks, a case that is missing, two places that disagree. Reproduce what you find there in the running product too.

Report only bugs you reproduced twice: severity, exact steps, expected, actual, evidence. Severity decides when the run stops, so rate what it does to the person it happens to, neither raise nor lower it, and say how rare it is:
- high = data loss, a security leak, a crash or a core flow that cannot be used
- medium = a feature works wrongly, or a page misleads or hinders the person
- low = it looks wrong, but the person can read and use everything
No matters of taste, nothing already recorded in ${coverageDir}/accepted-defects.md or as a decision. Stop every process and remove every database or container you started.

Final message: the bugs ordered by severity, with the number of each level, or exactly NO BUGS FOUND and what you covered.`

const ranges = (slot) =>
  ids.map((r) => `${r.label} ${r.start + slot * r.size}..${r.start + slot * r.size + r.size - 1}`).join(', ')

const fixerPrompt = (slot, report) => `Fix the confirmed bugs below. Work only in the git worktree ${worktrees}/qa-slot-${slot + 1} (create it if missing; a new one has no installed packages), never in the main checkout. First: git checkout -q -B qa${round}-slot-${slot + 1} ${head}. If that branch already exists with commits that ${head} lacks, or the worktree has uncommitted changes, do not discard them: use the branch name with -b added, or stop and report. Keep its build folders; they make the next round fast.

For each bug: write a test and see it fail, fix, see it pass. Then search for the same flaw elsewhere and fix the whole class. If a report is wrong or the behaviour is intended, record a one-line decision instead. What stays as it is goes into ${coverageDir.split(/[\\/]/).pop()}/accepted-defects.md of your worktree, one line for each: what, why, round ${round}.
${ids.length ? `Reserved numbers, use only these (other fixers work in parallel): ${ranges(slot)}.` : ''}
Run only the checks for what you changed (format, lint, types, the tests of the touched modules); the full suite runs after merging. Commit often and before any long check. Do not merge or push. Leave no background processes, and do not end while a command you started is still running.
${localOnly}
${fixerNotes}

Final message, under 2000 characters: bugs fixed (with the test seen failing first), not fixed and why, check results, branch name.

QA REPORT:
${report}`

const schema = {
  type: 'object',
  required: ['high', 'medium', 'low', 'report', 'covered'],
  properties: {
    high: { type: 'integer', minimum: 0, description: 'number of reproduced high bugs' },
    medium: { type: 'integer', minimum: 0, description: 'number of reproduced medium bugs' },
    low: { type: 'integer', minimum: 0, description: 'number of reproduced low bugs; all three 0 means NO BUGS FOUND' },
    report: { type: 'string', description: 'the full final message' },
    covered: { type: 'array', items: { type: 'string' }, description: 'ids from the assigned list that were actually exercised' },
  },
}

return await pipeline(
  testers,
  (t) => agent(testerPrompt(t), { label: `qa${round}:${t.name}`, phase: 'QA', schema }),
  async (found, t, i) => {
    if (!found) return { tester: t.name, failed: 'tester did not report' }
    const { high, medium, low } = found
    const bugs = high + medium + low
    if (bugs === 0) return { tester: t.name, bugs, high, medium, low, covered: found.covered }
    const fix = await agent(fixerPrompt(i, found.report), { label: `fix${round}:${t.name}`, phase: 'Fix' })
    return {
      tester: t.name,
      bugs, high, medium, low,
      covered: found.covered,
      report: found.report,
      branch: `qa${round}-slot-${i + 1}`,
      fix: fix || 'FIXER DID NOT REPORT',
    }
  },
)
