# find-fix-repeat

A plugin for Claude Code, Codex, Cursor / Grok Build and Antigravity that runs rounds of QA agents against your application. Each tester owns one area of the product and plays new people in every round. Fixers repair what the testers reproduce, and rounds repeat until two in a row find nothing.

## Install

**Claude Code**

```
/plugin marketplace add vigggon/find-fix-repeat
/plugin install find-fix-repeat@find-fix-repeat
```

**Codex**

```
codex plugin marketplace add vigggon/find-fix-repeat
codex plugin add find-fix-repeat@find-fix-repeat
```

**Grok Build, terminal** (reads the Claude format)

```
grok plugin marketplace add vigggon/find-fix-repeat
grok plugin install find-fix-repeat --trust
```

**Cursor / Grok Build desktop:** open Customize, import `https://github.com/vigggon/find-fix-repeat` from GitHub and install. Or clone the repository into `~/.cursor/plugins/local/find-fix-repeat` and reload.

**Antigravity**

```
agy plugin install https://github.com/vigggon/find-fix-repeat
```

The install steps follow each tool's documentation. None has been tried yet with this plugin: please open an issue if one fails.

Then ask: "Find, fix and repeat on this project."

## What happens

1. The agent reads your project and splits it into areas, one per tester. You adjust them.
2. It builds a coverage list, so every feature gets tested and no round repeats the same corners.
3. For every round it writes new personas, such as an auditor who exports everything or a phone user with touch only. The areas stay, the people change, so each round looks from an angle nobody has tried.
4. Testers run in parallel, each on its own instance, and start with the last round's fixes. A bug must be reproduced twice.
5. Each tester's bugs go to a fixer in its own git worktree: failing test first, then the whole class of the flaw.
6. Branches are merged and verified, and the next round starts, until two rounds in a row are clean.

## Before you run it

- **It costs a lot of tokens.** On a large app, one five-tester round used about 1.5 million tokens and an hour. The agent asks before starting.
- Testers run your application and fixers change your code. Use it on a repository under git, against local or disposable data, never production.
- Needs Python 3 for the coverage list, and subagents for parallel rounds (Claude Code can use its Workflow tool).

## Development

```
python -m unittest discover -s tests
```

MIT licensed.
