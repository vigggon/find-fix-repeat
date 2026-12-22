"""The coverage list of find-fix-repeat: which tester exercised which item, and in which round.

    python coverage.py --dir .find-fix-repeat add items.json          add or extend the list (history is kept)
    python coverage.py --dir .find-fix-repeat assign <round>          write each tester's list, least recently covered first
    python coverage.py --dir .find-fix-repeat record <round> out.json mark what the testers report as covered
    python coverage.py --dir .find-fix-repeat status

items.json: {"items": [{"id", "tester", "priority": "must|should|could", "title"}]}
out.json:   a list of {"covered": [ids]} objects, or {"result": [that list]}
"""
import argparse
import json
import pathlib
import sys

HEAD = "id\ttester\tlast_round\ttimes\tpriority\ttitle"
ORDER = {"must": 0, "should": 1, "could": 2}


def one_line(value):
    return " ".join(str(value).split())


class Coverage:
    def __init__(self, folder):
        self.folder = pathlib.Path(folder)
        self.file = self.folder / "coverage.tsv"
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
    sub.add_parser("status")
    args = parser.parse_args()
    coverage = Coverage(args.dir)
    if args.command == "add":
        coverage.add(args.items)
    elif args.command == "assign":
        coverage.assign(args.round, args.per_tester)
    elif args.command == "record":
        coverage.record(args.round, args.output)
    else:
        coverage.status()


if __name__ == "__main__":
    main()
