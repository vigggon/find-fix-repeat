---
name: find-fix-repeat
description: Use when asked to find, fix and repeat, to run a QA swarm or a fleet of testing agents, repeated QA rounds, or to "test everything and fix the bugs until there are none" on a whole application.
---

# Find, fix, repeat

Testers with different points of view use the running product, fixers repair what they reproduce, and rounds repeat until one finds nothing. The hard part is not finding bugs; it is covering everything, keeping parallel work from colliding, and keeping rounds fast.

**Before the first round, get a yes on three things:**
- **Cost.** Each round is up to two agents per role. On a large app, one five-tester round with no fixes used about 1.5 million tokens and an hour. Ask for a cap on rounds or spend.
- **Where testing happens.** Only instances you start yourselves, on disposable data. Never staging or production.
- **What you may change.** Commits, worktrees, branches and local merges. Never push unless they say so.

## 1. Read the project, then propose roles

Read the README, specs, routes, auth, data model and test commands. Propose 3 to 7 testers from what this product is, and let the user adjust them. Roles are never a fixed list.

| If the product has | Consider a tester who |
|---|---|
| any interface | is a daily user doing long sessions, checking numbers and state by hand |
| sign-in or a network surface | is an attacker |
| private or per-tenant data | is an outsider trying every read and write path |
| shared or live editing, offline, sync | is two people at once |
| a web UI | is on a phone, keyboard only, or another locale and time zone |
| an API, CLI or SDK | is a script author feeding it awkward input |
| stored data that survives releases | upgrades, restores and restarts it |
| money, mail or other side effects | retries, interrupts and doubles every action |

## 2. Make the coverage list

One item per feature or surface that a person can exercise, each owned by one tester. Build it from whatever lists the product's features (inventory, specs, routes, commands), then add surfaces those miss.

The script is `scripts/coverage.py` in the folder that holds this file; run it by that folder's full path (`<skill folder>` below).

```
python <skill folder>/scripts/coverage.py --dir .find-fix-repeat add items.json
python <skill folder>/scripts/coverage.py --dir .find-fix-repeat assign <round>
python <skill folder>/scripts/coverage.py --dir .find-fix-repeat record <round> <results file>
```

`items.json` is `{"items": [{"id", "tester", "priority": "must|should|could", "title"}]}`; `tester` matches the name in `args.testers`. `assign` gives each tester 45 items (`--per-tester` changes it) and `status` counts them.

Items come back least recently covered first. An item counts only if it was exercised in the running product, never by reading code. Commit `.find-fix-repeat/coverage.tsv`: it is what stops rounds from testing the same corners.

## 3. Run a round

`workflow.js` in this folder holds the prompts and documents their inputs at the top.

- **With a Workflow tool (Claude Code):** run it, passing those inputs as `args`.
- **Without one:** build each prompt from `testerPrompt` and `fixerPrompt` in that file and give it to your own subagent tool (Codex `spawn_agent`, Antigravity `invoke_subagent`, Grok Build `spawn_subagent`, Cursor the Task tool, Claude Code Agent). Start all testers together; when one reports bugs, start its fixer. Then write `[{"tester", "bugs", "covered"}]` to the results file for `record`. If your tool cannot run agents in parallel, run the roles one after another and say that the round will take longer. It runs the testers in parallel and sends each report with bugs straight to that tester's fixer.

In `testerNotes` and `fixerNotes`, give each role by name its own ports, database and test accounts, and say how to drive the product (its test tools are fine to drive with; a passing suite is not coverage). Add `.claude/worktrees/` to `.gitignore`. Move the `ids` ranges on every round; drop `ids` where numbering cannot collide (hash revisions).

What the prompts insist on, and why:

- **Reproduced twice**, with steps, expected, actual, evidence. Unreproduced reports waste fixer time.
- **Known issues are not bugs.** Point testers at the ledger of accepted defects and decisions, and have fixers add to it.
- **Own instance per tester**: database, ports, accounts. Tear it all down after.
- **Fix the class**: search for siblings of each flaw.
- **Failing test first.**
- **Reserved ID ranges per fixer** (migration numbers, issue ids, decision ids). Without them parallel fixers pick the same next number.

## 4. Merge and verify

Merge one fixer branch at a time. Full CI takes the longest, so run it **every second round**; in between, run the fast checks (format, lint, types, build) and the changed tests. Run the fast checks before every push, including after a last-minute edit to docs or config.

Record coverage before merging, so a failed merge does not lose it. On a merge conflict, resolve it keeping both fixes and rerun both fixes' tests. A failed full CI is fixed before the next round starts. Put the fixed bugs in the next round's `summary` and tell testers to recheck them.

## 5. Stop rule

Stop when a round finds **no bugs from any tester** and every item has been covered at least once. A round where a tester or fixer did not report is not clean: rerun it. If that clean round followed code changes without a full CI run, run it first. Do not stop because rounds feel quiet: ask the user if the counts stop falling after several rounds, or a fix needs a product decision.

Tell the user the count per round as it happens, including when it goes up. It usually does when coverage reaches new areas.

## Keep it fast and small

- **Reuse fixer worktrees** (one per role slot) and their build caches.
- Fixers run only tests for what they changed; the full suite runs once, after merging.
- **Watch the disk.** Agent worktrees with their build folders reached hundreds of gigabytes on a large Rust project. When the swarm ends, list the worktrees, show their size, and ask before removing; keep any with uncommitted work.
- **Pin tool versions** (language toolchain, package manager). An unpinned CI installs a newer one and fails on rules nobody saw locally.
- Test settings tuned for a big machine (parallel workers, threads) time out on a small CI agent. Make them overridable.
