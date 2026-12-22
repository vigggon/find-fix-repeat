# qa-swarm

A Claude Code plugin that runs rounds of QA agents against your application. Testers with different roles use the running product, fixers repair what they reproduce, and rounds repeat until one finds nothing.

## Install

```
/plugin marketplace add vigggon/qa-swarm
/plugin install qa-swarm@qa-swarm
```

Then ask: "Run a QA swarm on this project."

## What happens

1. Claude reads your project and proposes tester roles for it. You adjust them.
2. It builds a coverage list, so every feature gets tested and no round repeats the same corners.
3. Testers run in parallel, each on its own instance. A bug must be reproduced twice.
4. Each tester's bugs go to a fixer in its own git worktree: failing test first, then the whole class of the flaw.
5. Branches are merged and verified, and the next round starts, until a round is clean.

## Before you run it

- **It costs a lot of tokens.** On a large app, one five-tester round used about 1.5 million tokens and an hour. Claude asks before starting.
- Testers run your application and fixers change your code. Use it on a repository under git, against local or disposable data, never production.
- Needs Python 3 for the coverage list, and the Workflow tool for parallel rounds (subagents work too).

## Development

```
python -m unittest discover -s tests
```

MIT licensed.
