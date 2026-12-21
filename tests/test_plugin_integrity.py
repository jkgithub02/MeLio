import json
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
EXPECTED_SKILLS = [
    "compass",
    "frame",
    "ground",
    "blueprint",
    "iterate",
    "dissect",
    "audit",
    "distill",
]
EXPECTED_DISSECT_REFS = [
    "controls-and-bisection.md",
    "protocol-and-parity.md",
    "metric-sensitivity.md",
    "domain-adapters.md",
]


class TestPluginIntegrity(unittest.TestCase):
    def test_manifests_and_hooks_valid_json(self):
        for rel in [
            "plugin.json",
            "hooks.json",
            ".claude-plugin/plugin.json",
            "hooks/hooks.json",
        ]:
            path = REPO_ROOT / rel
            self.assertTrue(path.is_file(), f"Missing {rel}")
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertIsInstance(data, dict)

        self.assertEqual(json.loads((REPO_ROOT / "plugin.json").read_text(encoding="utf-8"))["name"], "MeLio")
        self.assertTrue((REPO_ROOT / "hooks" / "run-melio.cmd").is_file())
        self.assertTrue((REPO_ROOT / "rules" / "AGENTS.md").is_file())

    def test_all_skills_have_frontmatter_iron_law_hard_gate_and_rationalization_table(self):
        for name in EXPECTED_SKILLS:
            skill_file = REPO_ROOT / "skills" / name / "SKILL.md"
            self.assertTrue(skill_file.is_file(), f"Missing skill: {name}")
            text = skill_file.read_text(encoding="utf-8")
            self.assertTrue(text.startswith("---\n"), f"{name}: missing YAML frontmatter")
            self.assertIn(f"name: {name}", text, f"{name}: mismatched frontmatter name")
            self.assertIn("description:", text, f"{name}: missing description")
            self.assertIn("## Iron Law", text, f"{name}: missing Iron Law")
            self.assertIn("<HARD-GATE>", text, f"{name}: missing <HARD-GATE>")
            self.assertIn("</HARD-GATE>", text, f"{name}: unclosed <HARD-GATE>")
            self.assertIn("## Rationalization Table", text, f"{name}: missing Rationalization Table")
            self.assertIn("melio.py", text, f"{name}: must reference deterministic melio.py CLI")

    def test_dissect_reference_packs_exist(self):
        ref_dir = REPO_ROOT / "skills" / "dissect" / "references"
        for fname in EXPECTED_DISSECT_REFS:
            p = ref_dir / fname
            self.assertTrue(p.is_file(), f"Missing reference pack: {fname}")
            self.assertGreater(p.stat().st_size, 200, f"Reference pack too short: {fname}")

    def test_readme_documents_platforms_skills_and_cli(self):
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("Antigravity", readme)
        self.assertIn("Claude Code", readme)
        self.assertIn("melio.py", readme)
        for name in EXPECTED_SKILLS:
            self.assertIn(name, readme, f"README.md missing skill reference: {name}")


if __name__ == "__main__":
    unittest.main()
