# find-fix-repeat

A plugin for Claude Code, Codex, Cursor / Grok Build and Antigravity that runs rounds of QA agents against your application. Each tester owns one area of the product and plays new people in every round. Fixers repair what the testers reproduce, and rounds repeat until the stop rule you chose is met.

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

The install in Claude Code has been tried. The others follow each tool's documentation and have not: please open an issue if one fails.

Then ask: "Find, fix and repeat on this project."

## What happens

1. The agent reads your project and splits it into areas, one per tester. You adjust them.
2. It builds a coverage list, so every feature gets tested and no round repeats the same corners.
3. For every round it writes new personas, such as an auditor who exports everything or a phone user with touch only. The areas stay, the people change, so each round looks from an angle nobody has tried.
4. Testers run in parallel, each on its own instance, and start with the last round's fixes. A bug must be reproduced twice and is rated high, medium or low.
5. Each tester's bugs go to a fixer in its own git worktree: failing test first, then the whole class of the flaw.
6. Branches are merged and verified, and the next round starts, until your stop rule is met.

**Small product?** If one agent can read all its code, the skill starts with one agent that does that, and runs rounds only if you want more.

## You choose when it stops

| You want | It stops after two rounds in a row with |
|---|---|
| No serious bugs (recommended) | no high or medium bugs |
| Nothing dangerous, soon | no high bugs |
| No bugs at all | no bugs of any level; on a large app this may never happen |

You can add a maximum number of rounds and a budget. Bugs of every level are fixed; the level only decides whether a round counts as clean. If a run ends at its maximum number of rounds, one tester tries the last fixes and the result is called "not clean".

## What we measured

A small mail tool of about 4,000 lines, with 8 bugs planted that its 90 tests did not catch. One run of each, so read it as a hint, not as proof.

| | One agent, no skill | This plugin, two rounds |
|---|---|---|
| Bugs found | 18 | 43 |
| Of the 8 planted | 8 | 7 |
| Time | 25 minutes | 55 minutes |

The run found more than twice as many bugs, one of them a mistyped search filter that emptied the whole mailbox, but it missed one that reading the code shows. That is why small products now start with one agent, and why testers read code too. With that change, one tester on one of the four areas found the missed bug, and missed two others that the run had found. No single pass finds everything.

## Before you run it

- **It costs a lot of tokens.** On a large app, one five-tester round used about 1.5 million tokens and an hour. The agent asks before starting.
- Testers run your application and fixers change your code. Use it on a repository under git, against local or disposable data, never production.
- Needs Python 3 for the coverage list, Node to print the prompts in tools without workflows, and subagents for parallel rounds (Claude Code can use its Workflow tool).

To clone a whole product, from documentation to testing, see [clone-any-saas](https://github.com/vigggon/clone-any-saas), which contains this skill.

## Development

```
python -m unittest discover -s tests
```

MIT licensed.
