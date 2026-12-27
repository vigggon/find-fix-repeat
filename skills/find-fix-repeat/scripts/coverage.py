"""The records of find-fix-repeat: which tester exercised which item in which round, what each round found, and when to stop.

    python coverage.py --dir .find-fix-repeat add items.json          add or extend the list (history is kept)
    python coverage.py --dir .find-fix-repeat assign <round>          write each tester's list, least recently covered first
    python coverage.py --dir .find-fix-repeat record <round> out.json mark what is covered, count the bugs, say whether to stop
    python coverage.py --dir .find-fix-repeat stop-rule --level medium [--in-a-row 2] [--max-rounds N] [--budget "5 million tokens"]
    python coverage.py --dir .find-fix-repeat status

items.json: {"items": [{"id", "tester", "priority": "must|should|could", "title"}]}
out.json:   a list of {"tester", "high", "medium", "low", "covered": [ids], "fix": what the fixer said} objects, or {"result": [that list]}
stop-rule:  a bug of --level or worse starts the count of clean rounds over (low: any bug does)
"""
import argparse
import json
import pathlib
import sys

HEAD = "id\ttester\tlast_round\ttimes\tpriority\ttitle"
ORDER = {"must": 0, "should": 1, "could": 2}
LEVELS = ["high", "medium", "low"]
ROUNDS_HEAD = "round\thigh\tmedium\tlow\tcomplete"


def one_line(value):
    return " ".join(str(value).split())


class Coverage:
    def __init__(self, folder):
        self.folder = pathlib.Path(folder)
        self.file = self.folder / "coverage.tsv"
        self.rounds_file = self.folder / "rounds.tsv"
        self.rule_file = self.folder / "stop-rule.json"
        self.rows = {}
        if self.file.exists():
            for line in self.file.read_text(encoding="utf-8").splitlines()[1:]:
                ident, tester, last, times, priority, title = line.split("\t")
                self.rows[ident] = {"tester": tester, "last": int(last), "times": int(times), "priority": priority, "title": title}

    def save(self):
        self.folder.mkdir(parents=True, exist_ok=True)
        lines = [HEAD] + [
            "\t".join([i, r["tester"], str(r["last"]), str(r["times"]), r["priority"], r["title"]])
            for i, r in sorted(self.rows.items(), key=lambda kv: (kv[1]["tester"], kv[0]))
        ]
        self.file.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")

    def add(self, source):
        for item in json.loads(pathlib.Path(source).read_text(encoding="utf-8"))["items"]:
            if item["priority"] not in ORDER:
                sys.exit(f"{item['id']}: priority must be one of {', '.join(ORDER)}")
            row = self.rows.setdefault(one_line(item["id"]), {"last": 0, "times": 0})
            row.update(tester=one_line(item["tester"]), priority=item["priority"], title=one_line(item["title"]))
        self.save()
        self.status()

    def assign(self, rnd, per_tester):
        folder = self.folder / f"round-{rnd}"
        folder.mkdir(parents=True, exist_ok=True)
        for tester in sorted({r["tester"] for r in self.rows.values()}):
            mine = [(i, r) for i, r in self.rows.items() if r["tester"] == tester]
            mine.sort(key=lambda kv: (kv[1]["last"], ORDER[kv[1]["priority"]], kv[0]))
            body = [f"# Round {rnd}, {tester}: assigned items, least recently covered first", ""]
            for ident, row in mine[:per_tester]:
                seen = f"round {row['last']}" if row["last"] else "never"
                body.append(f"- {ident} ({row['priority']}, covered: {seen}) {row['title']}")
            (folder / f"{tester}.md").write_text("\n".join(body) + "\n", encoding="utf-8")
        print(folder)

    def record(self, rnd, output):
        data = json.loads(pathlib.Path(output).read_text(encoding="utf-8"))
        results = data["result"] if isinstance(data, dict) else data
        unknown = []
        for result in results:
            for ident in sorted(set((result or {}).get("covered") or [])):
                if ident in self.rows:
                    self.rows[ident]["last"] = rnd
                    self.rows[ident]["times"] += 1
                else:
                    unknown.append(ident)
        if unknown:
            print("unknown ids (not counted):", ", ".join(unknown[:20]))
        self.save()
        self.status()
        self.count(rnd, results)
        print(self.verdict())

    def rounds(self):
        if not self.rounds_file.exists():
            return {}
        found = {}
        for line in self.rounds_file.read_text(encoding="utf-8").splitlines()[1:]:
            rnd, high, medium, low, complete = line.split("\t")
            found[int(rnd)] = {"high": int(high), "medium": int(medium), "low": int(low), "complete": complete == "yes"}
        return found

    def count(self, rnd, results):
        """Counts the bugs of a round. It is complete when every tester of the list reported a number for each level, and every bug found has a fixer's report."""
        reports = [r for r in results if r and not r.get("failed") and all(isinstance(r.get(level), int) for level in LEVELS)]
        silent = {r["tester"] for r in self.rows.values()} - {r.get("tester") for r in reports}
        complete = len(reports) == len(results) and not silent and not any(
            r.get("fix") in (None, "", "FIXER DID NOT REPORT") if any(r[level] for level in LEVELS) else r.get("fix") == "FIXER DID NOT REPORT" for r in reports
        )
        rounds = self.rounds()
        rounds[rnd] = {level: sum(r[level] for r in reports) for level in LEVELS} | {"complete": complete}
        lines = [ROUNDS_HEAD] + [
            "\t".join([str(n), *(str(r[level]) for level in LEVELS), "yes" if r["complete"] else "no"]) for n, r in sorted(rounds.items())
        ]
        self.rounds_file.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        counts = ", ".join(f"{rounds[rnd][level]} {level}" for level in LEVELS)
        print(f"round {rnd}: {counts}" + ("" if complete else " (incomplete: a tester or fixer did not report)"))

    def set_rule(self, level, in_a_row, max_rounds, budget):
        if in_a_row < 1 or (max_rounds is not None and max_rounds < 1):
            sys.exit("the number of rounds must be 1 or more")
        self.folder.mkdir(parents=True, exist_ok=True)
        rule = {"level": level, "in_a_row": in_a_row, "max_rounds": max_rounds, "budget": budget}
        self.rule_file.write_text(json.dumps(rule, indent=2) + "\n", encoding="utf-8", newline="\n")
        print("stop rule:", json.dumps(rule))
        if max_rounds:
            print("A run that ends at the limit ends with fixes that nobody has tried: tell the user, and keep room for one short check of them.")

    def verdict(self):
        if not self.rule_file.exists():
            return "no stop rule yet: ask the user which one, then set it with stop-rule"
        rule = json.loads(self.rule_file.read_text(encoding="utf-8"))
        rounds = self.rounds()
        counted = LEVELS[: LEVELS.index(rule["level"]) + 1]
        what = "no bugs" if rule["level"] == "low" else "no " + " or ".join(counted) + " bugs"
        row, rnd = 0, max(rounds, default=0)
        while rnd in rounds and rounds[rnd]["complete"] and not any(rounds[rnd][level] for level in counted):
            row, rnd = row + 1, rnd - 1
        never = sum(1 for r in self.rows.values() if not r["last"])
        if row >= rule["in_a_row"] and not never:
            return f"STOP: {row} in a row with {what}"
        state = f"{row} of {rule['in_a_row']} rounds in a row with {what}" + (f", {never} items never covered" if never else "")
        if rule["max_rounds"] and len(rounds) >= rule["max_rounds"]:
            return f"STOP: the limit of {rule['max_rounds']} rounds is reached, not clean ({state})"
        return f"CONTINUE: {state}" + (f"; check the budget first: {rule['budget']}" if rule["budget"] else "")

    def status(self):
        never = sum(1 for r in self.rows.values() if not r["last"])
        print(f"{len(self.rows)} items, {len(self.rows) - never} covered, {never} never covered")
        for tester in sorted({r["tester"] for r in self.rows.values()}):
            mine = [r for r in self.rows.values() if r["tester"] == tester]
            print(f"  {tester}: {sum(1 for r in mine if r['last'])}/{len(mine)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dir", default=".find-fix-repeat", help="where the list and the assignments live")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("add").add_argument("items")
    assign = sub.add_parser("assign")
    assign.add_argument("round", type=int)
    assign.add_argument("--per-tester", type=int, default=45)
    record = sub.add_parser("record")
    record.add_argument("round", type=int)
    record.add_argument("output")
    rule = sub.add_parser("stop-rule")
    rule.add_argument("--level", required=True, choices=LEVELS, help="a bug of this level or worse starts the count over")
    rule.add_argument("--in-a-row", type=int, default=2, help="clean rounds needed")
    rule.add_argument("--max-rounds", type=int, help="stop after this many rounds, clean or not")
    rule.add_argument("--budget", help="what the user will spend, in their words; the agent checks it")
    sub.add_parser("status")
    args = parser.parse_args()
    coverage = Coverage(args.dir)
    if args.command == "add":
        coverage.add(args.items)
    elif args.command == "assign":
        coverage.assign(args.round, args.per_tester)
    elif args.command == "record":
        coverage.record(args.round, args.output)
    elif args.command == "stop-rule":
        coverage.set_rule(args.level, args.in_a_row, args.max_rounds, args.budget)
    else:
        coverage.status()
        print(coverage.verdict())


if __name__ == "__main__":
    main()
