---
name: find-fix-repeat
description: Use when asked to find, fix and repeat, to run a QA swarm or a fleet of testing agents, repeated QA rounds, or to "test everything and fix the bugs until there are none" on a whole application.
---

# Find, fix, repeat

Each tester owns one area of the product and plays new people in every round. Fixers repair what the testers reproduce, and rounds repeat until the stop rule the user chose is met. The hard part is not finding bugs; it is covering everything, keeping parallel work from colliding, and keeping rounds fast.

**Before the first round, settle four things with the user:**
- **Cost.** Each round is up to two agents per area. On a large app, count on one to two million tokens and an hour or more for a five-tester round, before fixes.
- **When to stop.** Let them choose from the table below.
- **Where testing happens.** Only instances you start yourselves, on disposable data. Never staging or production.
- **What you may change.** Commits, worktrees, branches and local merges. Never push unless they say so.

Every bug is rated and, unless the user says otherwise, fixed. The level only decides whether a round counts as clean:

| Level | Meaning |
|---|---|
| high | data loss, a security leak, a crash or a core flow that cannot be used |
| medium | a feature works wrongly, or a page misleads or hinders the person |
| low | it looks wrong, but the person can read and use everything |

| The user wants | Stops after two rounds in a row with | Set with |
|---|---|---|
| **No serious bugs** (recommend this) | no high or medium bugs | `stop-rule --level medium` |
| Nothing dangerous, soon | no high bugs | `stop-rule --level high` |
| No bugs at all; on a large app this may never happen | no bugs of any level | `stop-rule --level low` |

Any of them can also have limits, and on a large app should: `--max-rounds 5` and `--budget "5 million tokens"`. `--in-a-row 1` or `3` changes the number of clean rounds. If the user has already said when to stop, set that without asking again.

Whatever the rule, every item on the coverage list must also have been covered once; tell the user, because on a large app that can take extra rounds. If they do not want low bugs fixed, say in `fixerNotes` that low bugs are only recorded as accepted defects.

**Is the product small?** If one agent can read all its code, start with that: one agent that reads everything, tries it and fixes. Then run rounds if the user wants more than that: they take longer and find more.

## 1. Read the project, then propose areas

Read the README, specs, routes, auth, data model and test commands. Split what the product does into 3 to 7 areas, such as "sign-in, settings and navigation" or "API, integrations, import and export". One tester owns each area, and the areas stay the same for the whole run. Let the user adjust them.

## 2. Make the coverage list

One item per feature or surface that a person can exercise, each owned by one tester. Build it from whatever lists the product's features (inventory, specs, routes, commands), then add surfaces those miss.

The script is `scripts/coverage.py` in the folder that holds this file; run it by that folder's full path (`<skill folder>` below).

```
python <skill folder>/scripts/coverage.py --dir .find-fix-repeat add items.json
python <skill folder>/scripts/coverage.py --dir .find-fix-repeat assign <round>
python <skill folder>/scripts/coverage.py --dir .find-fix-repeat record <round> <results file>
python <skill folder>/scripts/coverage.py --dir .find-fix-repeat stop-rule --level medium --max-rounds 5
```

`items.json` is `{"items": [{"id", "tester", "priority": "must|should|could", "title"}]}`; `tester` matches the name in `args.testers`. `assign` writes 45 items per tester (`--per-tester` changes it) to `.find-fix-repeat/round-<n>/<tester>.md`, and `status` counts what is covered. `args.coverageDir` is the absolute path of `.find-fix-repeat`.

Items come back least recently covered first. When testers cover everything in every round, the items are too large: split those where they name gaps. An item counts only if it was exercised in the running product, never by reading code. Commit `.find-fix-repeat`, except the `round-<n>` folders: they stop rounds from testing the same corners, and keep the counts and the rule when the conversation is gone.

## 3. Write new personas for every round

The area says **what** a tester covers; the persona says **who** they are this round. A tester who comes back as the same person walks the same paths again, so the bug count falls while the bugs stay.

Before each round, write for every area one persona text with:

1. **Two or three people**, played one after another. Each has a job, a situation and a way of working: "an auditor who exports everything and compares it with the screens", not "a power user".
2. **What each of them does** that nobody in an earlier round did in this area.

Append them to `.find-fix-repeat/personas.md` under `## Round <n>`, one line per area, and commit it. Read the earlier rounds there first: every person is new, also after a clean round.

Take ideas from what this product is:

| If the product has | People to consider |
|---|---|
| any interface | a daily user in a long session who checks numbers by hand; a newcomer who reads every word; a designer who judges only by eye |
| sign-in or a network surface | an attacker; a curious outsider; someone on a shared computer |
| private or per-tenant data | someone whose role was just lowered; the deputy of an owner who left |
| shared or live editing, offline, sync | two people in the same second; someone back after a week offline |
| a web UI | a phone, touch only, keyboard only, a screen reader, another alphabet or time zone |
| an API, CLI or SDK | a script author with awkward input; an integrator who has only the docs |
| stored data that survives releases | someone who upgrades, restores and restarts; someone cleaning up two years of mess |
| money, mail or other side effects | someone who retries, interrupts and doubles every action; someone who reads only the mails |

## 4. Run a round

`workflow.js` in this folder holds the prompts and documents their inputs at the top.

- **With a Workflow tool (Claude Code):** run it, passing those inputs as `args`. It runs the testers in parallel and sends each report with bugs straight to that tester's fixer.
- **Without one:** write those inputs to a file, print each prompt with `node <skill folder>/scripts/prompts.mjs args.json <tester>` (or `fix <slot> report.txt`) and give it to your own subagent tool (Codex `spawn_agent`, Antigravity `invoke_subagent`, Grok Build `spawn_subagent`, Cursor the Task tool, Claude Code Agent). Start all testers together; when one reports bugs, start its fixer. When the fixers are done, write `[{"tester", "high", "medium", "low", "covered", "fix"}]` to the results file for `record`; `fix` is what the fixer reported. If your tool cannot run agents in parallel, run the testers one after another and say that the round will take longer.

On a small product testers meet the same bugs. Then wait for all reports, drop the duplicates, and split the bugs between the fixers by source file.

In `testerNotes` and `fixerNotes`, give each tester by name its own ports, database and test accounts, and say how to drive the product (its test tools are fine to drive with; a passing suite is not coverage). Add `.claude/worktrees/` to `.gitignore`. Move the `ids` ranges on every round; drop `ids` where numbering cannot collide (hash revisions).

What the prompts insist on, and why:

- **Reproduced twice**, with steps, expected, actual, evidence. Unreproduced reports waste fixer time.
- **Known issues are not bugs.** They are in `.find-fix-repeat/accepted-defects.md`, one line each, and in the project's own decisions. Testers read them, fixers add to them; when that file conflicts in a merge, keep both sides.
- **Own instance per tester**: database, ports, accounts. Tear it all down after.
- **Servers listen on 127.0.0.1 only.** On all addresses, each new copy of the server brings up a firewall question on the user's screen, several in every round, and opens the test instance to the network. Before round 1, find the setting that decides where the product listens and put it in `testerNotes` and `fixerNotes`; if there is none, propose adding one.
- **Fix the class**: search for siblings of each flaw.
- **Failing test first.**
- **Reserved ID ranges per fixer** (migration numbers, issue ids, decision ids). Without them parallel fixers pick the same next number.

## 5. Merge and verify

Merge one fixer branch at a time. If the full CI takes a few minutes, run it after every round. If it takes long, run it **every second round**; in between, run the fast checks (format, lint, types, build) and the changed tests. Run the fast checks before every push, including after a last-minute edit to docs or config.

Record coverage before merging, so a failed merge does not lose it. On a merge conflict, resolve it keeping both fixes and rerun both fixes' tests. A failed full CI is fixed before the next round starts. A test that fails only sometimes is a bug too: fix it at once, or it costs a rerun in every round. Put the fixed bugs in the next round's `summary`: testers look at those fixes and at what stands beside them first, because a fix can break its neighbour.

## 6. Stop or go on

`record` counts the round per level, keeps it in `rounds.tsv` and ends with a verdict by the user's rule:

- **CONTINUE**: run the next round, with the next number. With a budget, check first that the round fits in what is left; if it does not, stop.
- **STOP: ... in a row**: the rule is met and every item has been covered. The last fixes had no round after them: run the full CI, and tell the user that no tester has tried those fixes.
- **STOP: the limit ...**: nobody has tried the last fixes. Let one tester try only those, then say that it stopped at the limit and is not clean, with the last counts.
- **no stop rule yet**: ask the user.

"(incomplete)" after the counts means that a tester or fixer did not report. That round is never clean. Finish any missing fixes, and go on with a new round number: recording the same round again replaces its counts and would hide what it found.

If a fixer showed that a report was wrong or the behaviour intended, take that bug out of the counts in the results file before you record it, and tell the user which one and why.

Never change the rule or a severity to reach a stop; only the user changes the rule, at any time, by the same command. If code changed since the last full CI run, run it before you call the run finished.

After each round tell the user the count per level, such as "round 4: 0 high, 3 medium, 9 low", including when it goes up. It usually does when coverage or personas reach something new. If the counts stop falling for several rounds, say so and ask whether to go on, change the rule or stop.

## Keep it fast and small

- **Reuse fixer worktrees** (one per area) and their build caches.
- Fixers run only tests for what they changed; the full suite runs once, after merging.
- **Watch the disk.** Agent worktrees with their build folders can reach hundreds of gigabytes. When the swarm ends, list the worktrees, show their size, and ask before removing; keep any with uncommitted work.
- **Pin tool versions** (language toolchain, package manager). An unpinned CI installs a newer one and fails on rules nobody saw locally.
- Test settings tuned for a big machine (parallel workers, threads) time out on a small CI agent. Make them overridable.
