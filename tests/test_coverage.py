"""Tests for the coverage list: python -m unittest discover -s tests"""
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "skills" / "find-fix-repeat" / "scripts" / "coverage.py"

ITEMS = {"items": [
    {"id": "auth-1", "tester": "attacker", "priority": "must", "title": "Sign in"},
    {"id": "auth-2", "tester": "attacker", "priority": "could", "title": "Remember me"},
    {"id": "iss-1", "tester": "daily-user", "priority": "should", "title": "Create an issue"},
    {"id": "iss-2", "tester": "daily-user", "priority": "must", "title": "Delete an issue"},
]}


class Coverage(unittest.TestCase):
    def setUp(self):
        self.dir = pathlib.Path(tempfile.mkdtemp())
        (self.dir / "items.json").write_text(json.dumps(ITEMS), encoding="utf-8")

    def run_cli(self, *args, ok=True):
        p = subprocess.run([sys.executable, str(SCRIPT), "--dir", str(self.dir), *args], capture_output=True, text=True)
        if ok:
            self.assertEqual(p.returncode, 0, p.stderr)
        return p

    def assigned(self, rnd, tester):
        text = (self.dir / f"round-{rnd}" / f"{tester}.md").read_text(encoding="utf-8")
        return [line.split()[1] for line in text.splitlines() if line.startswith("- ")]

    def test_never_covered_items_come_first_then_by_priority(self):
        self.run_cli("add", str(self.dir / "items.json"))
        self.run_cli("assign", "1")
        self.assertEqual(self.assigned(1, "daily-user"), ["iss-2", "iss-1"])

    def test_recorded_items_move_to_the_back_and_unknown_ids_are_reported(self):
        self.run_cli("add", str(self.dir / "items.json"))
        (self.dir / "out.json").write_text(json.dumps({"result": [{"tester": "daily-user", "covered": ["iss-2", "nope"]}]}), encoding="utf-8")
        p = self.run_cli("record", "1", str(self.dir / "out.json"))
        self.assertIn("nope", p.stdout)
        self.run_cli("assign", "2")
        self.assertEqual(self.assigned(2, "daily-user"), ["iss-1", "iss-2"])

    def test_adding_again_keeps_history(self):
        self.run_cli("add", str(self.dir / "items.json"))
        (self.dir / "out.json").write_text(json.dumps([{"covered": ["auth-1"]}]), encoding="utf-8")
        self.run_cli("record", "3", str(self.dir / "out.json"))
        self.run_cli("add", str(self.dir / "items.json"))
        self.assertIn("auth-1\tattacker\t3\t1", (self.dir / "coverage.tsv").read_text(encoding="utf-8"))

    def test_status_counts_never_covered(self):
        self.run_cli("add", str(self.dir / "items.json"))
        self.assertIn("4 items, 0 covered, 4 never covered", self.run_cli("status").stdout)

    def test_a_tab_or_newline_in_a_title_cannot_break_the_file(self):
        (self.dir / "bad.json").write_text(json.dumps({"items": [{"id": "x", "tester": "t", "priority": "must", "title": "a\tb\nc"}]}), encoding="utf-8")
        self.run_cli("add", str(self.dir / "bad.json"))
        self.assertIn("1 items", self.run_cli("status").stdout)


if __name__ == "__main__":
    unittest.main()
