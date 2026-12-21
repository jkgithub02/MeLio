import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CLI = REPO_ROOT / "scripts" / "melio.py"


def invoke_hook(event: str, payload: dict) -> dict:
    res = subprocess.run(
        [sys.executable, str(CLI), "hook", "claude", event],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, f"Hook failed: {res.stderr}"
    return json.loads(res.stdout)


def run_cli(args: list[str], cwd: Path) -> None:
    res = subprocess.run([sys.executable, str(CLI), "--root", str(cwd), *args], capture_output=True, text=True)
    assert res.returncode == 0, res.stderr


class TestClaudeHooks(unittest.TestCase):
    def test_session_start_precompact_and_pretooluse(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["init", "--name", "cc-proj"], root)

            out_start = invoke_hook("SessionStart", {"cwd": tmp})
            self.assertEqual(out_start["hookSpecificOutput"]["hookEventName"], "SessionStart")
            self.assertIn("cc-proj", out_start["hookSpecificOutput"]["additionalContext"])

            out_compact = invoke_hook("PreCompact", {"cwd": tmp})
            self.assertEqual(out_compact["hookSpecificOutput"]["hookEventName"], "PreCompact")
            self.assertTrue((root / ".melio" / ".compact_snapshot.json").is_file())

            out_deny = invoke_hook("PreToolUse", {"cwd": tmp, "tool_input": {"command": "killall python"}})
            self.assertEqual(out_deny["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_silent_passthrough_without_melio_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out_tool = invoke_hook("PreToolUse", {"cwd": tmp, "tool_input": {"command": "killall python"}})
            self.assertEqual(out_tool["hookSpecificOutput"]["permissionDecision"], "allow")

            out_compact = invoke_hook("PreCompact", {"cwd": tmp})
            self.assertEqual(out_compact["hookSpecificOutput"]["hookEventName"], "PreCompact")
            self.assertEqual(out_compact["hookSpecificOutput"]["additionalContext"], "")
            self.assertFalse((root / ".melio").exists())


if __name__ == "__main__":
    unittest.main()
