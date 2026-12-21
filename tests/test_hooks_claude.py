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

    def test_unflagged_command_defers_to_normal_permissions(self):
        """An allowed command must return no decision: a Claude Code "allow" would skip the user's permission prompt."""
        with tempfile.TemporaryDirectory() as tmp:
            run_cli(["init", "--name", "cc-proj"], Path(tmp))
            out = invoke_hook("PreToolUse", {"cwd": tmp, "tool_input": {"command": "ls -la"}})
            self.assertEqual(out, {})

    def test_silent_passthrough_without_melio_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out_tool = invoke_hook("PreToolUse", {"cwd": tmp, "tool_input": {"command": "killall python"}})
            self.assertEqual(out_tool, {})

            out_compact = invoke_hook("PreCompact", {"cwd": tmp})
            self.assertEqual(out_compact["hookSpecificOutput"]["hookEventName"], "PreCompact")
            self.assertEqual(out_compact["hookSpecificOutput"]["additionalContext"], "")
            self.assertFalse((root / ".melio").exists())

    def test_malformed_stdin_and_null_payload_fail_open(self):
        res_bad_json = subprocess.run(
            [sys.executable, str(CLI), "hook", "claude", "PreToolUse"],
            input="{not valid json",
            capture_output=True,
            text=True,
        )
        self.assertEqual(res_bad_json.returncode, 0, res_bad_json.stderr)
        self.assertEqual(
            json.loads(res_bad_json.stdout),
            {},
        )

        res_bad_session = subprocess.run(
            [sys.executable, str(CLI), "hook", "claude", "SessionStart"],
            input="{not valid json",
            capture_output=True,
            text=True,
        )
        self.assertEqual(res_bad_session.returncode, 0, res_bad_session.stderr)
        self.assertEqual(json.loads(res_bad_session.stdout), {})

        out_null_args = invoke_hook("PreToolUse", {"toolCall": {"args": None}})
        self.assertEqual(out_null_args, {})

        out_null_input = invoke_hook("PreToolUse", {"tool_input": None})
        self.assertEqual(out_null_input, {})

        out_non_str_cmd = invoke_hook("PreToolUse", {"tool_input": {"command": 123}})
        self.assertEqual(out_non_str_cmd, {})


if __name__ == "__main__":
    unittest.main()
