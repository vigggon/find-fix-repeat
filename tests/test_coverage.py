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

    def round(self, rnd, high=0, medium=0, low=0, **changes):
        """Records a round where the attacker found this and the daily user nothing; both covered all they own."""
        results = [
            {"tester": "attacker", "high": high, "medium": medium, "low": low, "covered": ["auth-1", "auth-2"],
             **({"fix": "fixed"} if high + medium + low else {}), **changes},
            {"tester": "daily-user", "high": 0, "medium": 0, "low": 0, "covered": ["iss-1", "iss-2"]},
        ]
        (self.dir / "out.json").write_text(json.dumps(results), encoding="utf-8")
        return self.run_cli("record", str(rnd), str(self.dir / "out.json")).stdout

    def rule(self, *args):
        self.run_cli("add", str(self.dir / "items.json"))
        return self.run_cli("stop-rule", *args)

    def test_a_round_is_counted_per_level(self):
        self.rule("--level", "medium")
        self.assertIn("round 1: 1 high, 2 medium, 3 low", self.round(1, 1, 2, 3))

    def test_two_rounds_without_a_serious_bug_stop_the_run_though_small_ones_are_found(self):
        self.rule("--level", "medium")
        self.assertIn("CONTINUE", self.round(1, low=4))
        self.assertIn("STOP", self.round(2, low=1))

    def test_a_bug_of_the_level_starts_the_count_over(self):
        self.rule("--level", "medium")
        self.round(1)
        self.assertIn("CONTINUE", self.round(2, medium=1))
        self.assertIn("CONTINUE", self.round(3))
        self.assertIn("STOP", self.round(4))

    def test_the_strictest_level_counts_every_bug_and_the_loosest_only_high_ones(self):
        self.rule("--level", "low", "--in-a-row", "1")
        self.assertIn("CONTINUE", self.round(1, low=1))
        self.run_cli("stop-rule", "--level", "high", "--in-a-row", "1")
        self.assertIn("STOP", self.round(2, medium=5))

    def test_a_round_where_somebody_did_not_report_is_not_clean(self):
        self.rule("--level", "low", "--in-a-row", "1")
        self.assertIn("incomplete", self.round(1, failed="tester did not report"))
        self.assertIn("CONTINUE", self.round(2, fix="FIXER DID NOT REPORT"))
        (self.dir / "out.json").write_text(json.dumps([{"tester": "attacker", "high": 0, "medium": 0, "low": 0, "covered": []}]), encoding="utf-8")
        self.assertIn("CONTINUE", self.run_cli("record", "3", str(self.dir / "out.json")).stdout)

    def test_bugs_without_a_word_of_a_fixer_are_not_finished(self):
        self.rule("--level", "high", "--in-a-row", "1")
        self.assertIn("incomplete", self.round(1, low=1, fix=None))

    def test_a_limit_of_rounds_warns_of_untried_fixes(self):
        self.assertIn("nobody has tried", self.rule("--level", "medium", "--max-rounds", "2").stdout)
        self.assertNotIn("nobody has tried", self.rule("--level", "medium").stdout)

    def test_a_report_without_counts_is_not_taken_for_clean(self):
        self.rule("--level", "low", "--in-a-row", "1")
        (self.dir / "out.json").write_text(json.dumps([{"tester": t, "covered": []} for t in ("attacker", "daily-user")]), encoding="utf-8")
        self.assertIn("incomplete", self.run_cli("record", "1", str(self.dir / "out.json")).stdout)

    def test_a_missing_round_breaks_the_row_and_a_rerun_replaces_its_round(self):
        self.rule("--level", "low")
        self.round(1)
        self.assertIn("CONTINUE", self.round(3))
        self.round(2, high=1)
        self.assertIn("STOP", self.round(2))

    def test_items_never_covered_keep_the_run_going(self):
        self.rule("--level", "low", "--in-a-row", "1")
        self.assertIn("never covered", self.round(1, covered=["auth-1"]))
        self.assertIn("STOP", self.round(2))

    def test_the_limit_of_rounds_stops_and_says_that_it_is_not_clean(self):
        self.rule("--level", "medium", "--max-rounds", "2")
        self.assertIn("CONTINUE", self.round(1, high=1))
        out = self.round(2, high=1)
        self.assertIn("STOP: the limit of 2 rounds", out)
        self.assertIn("not clean", out)

    def test_the_spending_limit_is_kept_and_repeated(self):
        self.rule("--level", "medium", "--budget", "5 million tokens")
        self.assertIn("5 million tokens", self.round(1, high=1))

    def test_without_a_rule_the_user_is_to_be_asked(self):
        self.run_cli("add", str(self.dir / "items.json"))
        self.assertIn("no stop rule", self.round(1))


if __name__ == "__main__":
    unittest.main()
