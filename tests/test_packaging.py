"""The same skill ships to several tools: one name and version everywhere, and nothing only one tool understands."""
import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
MANIFESTS = ["plugin.json", ".claude-plugin/plugin.json", ".cursor-plugin/plugin.json", ".antigravity-plugin/plugin.json"]
MARKETPLACES = [".claude-plugin/marketplace.json", ".cursor-plugin/marketplace.json"]


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class Packaging(unittest.TestCase):
    def test_every_manifest_has_the_same_name_and_version(self):
        versions = {load(p)["version"] for p in MANIFESTS} | {load(p)["plugins"][0]["version"] for p in MARKETPLACES}
        self.assertEqual(len(versions), 1, versions)
        self.assertEqual({load(p)["name"] for p in MANIFESTS + MARKETPLACES}, {"find-fix-repeat"})

    def test_the_skill_finds_its_files_by_relative_path(self):
        text = (ROOT / "skills/find-fix-repeat/SKILL.md").read_text(encoding="utf-8")
        self.assertNotIn("CLAUDE_PLUGIN_ROOT", text)
        for name in ("scripts/coverage.py", "workflow.js"):
            self.assertIn(name, text)
            self.assertTrue((ROOT / "skills/find-fix-repeat" / name).is_file(), name)

    def test_the_skill_says_how_to_run_a_round_without_a_workflow_tool(self):
        text = (ROOT / "skills/find-fix-repeat/SKILL.md").read_text(encoding="utf-8")
        for needed in ("invoke_subagent", "spawn_subagent", "spawn_agent", "testerPrompt", "fixerPrompt"):
            self.assertIn(needed, text)

    def test_the_user_chooses_when_to_stop(self):
        text = (ROOT / "skills/find-fix-repeat/SKILL.md").read_text(encoding="utf-8")
        for needed in ("stop-rule", "--level medium", "--level low", "--level high", "--max-rounds", "--budget"):
            self.assertIn(needed, text)

    def test_codex_finds_the_plugin_at_the_repository_root(self):
        entry = load(".agents/plugins/marketplace.json")["plugins"][0]
        self.assertEqual((entry["name"], entry["source"]), ("find-fix-repeat", {"source": "local", "path": "./"}))
        self.assertIn("agent-plugins.org", load("plugin.json")["$schema"])


if __name__ == "__main__":
    unittest.main()
