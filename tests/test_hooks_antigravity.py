import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CLI = REPO_ROOT / "scripts" / "melio.py"


def invoke_hook(platform: str, event: str, payload: dict) -> dict:
    res = subprocess.run(
        [sys.executable, str(CLI), "hook", platform, event],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, f"Hook failed: {res.stderr}"
    return json.loads(res.stdout)


def run_cli(args: list[str], cwd: Path) -> None:
    res = subprocess.run([sys.executable, str(CLI), "--root", str(cwd), *args], capture_output=True, text=True)
    assert res.returncode == 0, res.stderr


class TestAntigravityHooks(unittest.TestCase):
    def test_silent_passthrough_without_melio_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = invoke_hook(
                "antigravity",
                "PreToolUse",
                {"workspacePaths": [tmp], "toolCall": {"name": "run_command", "args": {"CommandLine": "rm -rf foo"}}},
            )
            self.assertEqual(out, {"decision": "ask"})

    def test_session_start_injects_compass_and_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["init", "--name", "ag-test"], root)
            out = invoke_hook("antigravity", "SessionStart", {"workspacePaths": [tmp]})
            msg = out["injectSteps"][0]["systemMessage"]["systemMessage"]
            self.assertIn("MeLio State", msg)
            self.assertIn("ag-test", msg)

    def test_pretooluse_hybrid_rules(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["init"], root)
            protected = root / "important_data"
            protected.mkdir()
            policy_path = root / ".melio" / "policy.json"
            policy = json.loads(policy_path.read_text(encoding="utf-8"))
            policy["allowed_gpus"] = [0, 1]
            policy["protected_paths"] = ["important_data"]
            policy_path.write_text(json.dumps(policy), encoding="utf-8")
            (root / "test_split").mkdir()
            run_cli(["dataset", "register", "final_test", "--role", "test", "--path", "test_split"], root)

            # 1. Protected rm -> deny
            d1 = invoke_hook(
                "antigravity",
                "PreToolUse",
                {"workspacePaths": [tmp], "toolCall": {"name": "run_command", "args": {"CommandLine": "rm -rf important_data"}}},
            )
            self.assertEqual(d1["decision"], "deny")

            # 2. Non-PID kill -> deny
            d2 = invoke_hook(
                "antigravity",
                "PreToolUse",
                {"workspacePaths": [tmp], "toolCall": {"name": "run_command", "args": {"CommandLine": "pkill -f python"}}},
            )
            self.assertEqual(d2["decision"], "deny")

            # 3. Disallowed GPU -> deny
            d3 = invoke_hook(
                "antigravity",
                "PreToolUse",
                {"workspacePaths": [tmp], "toolCall": {"name": "run_command", "args": {"CommandLine": "CUDA_VISIBLE_DEVICES=4 python run.py"}}},
            )
            self.assertEqual(d3["decision"], "deny")

            # 4. Test set access outside audit -> ask
            d4 = invoke_hook(
                "antigravity",
                "PreToolUse",
                {"workspacePaths": [tmp], "toolCall": {"name": "run_command", "args": {"CommandLine": "python eval.py --data test_split"}}},
            )
            self.assertEqual(d4["decision"], "ask")

            # 5. Train without spec -> ask
            d5 = invoke_hook(
                "antigravity",
                "PreToolUse",
                {"workspacePaths": [tmp], "toolCall": {"name": "run_command", "args": {"CommandLine": "CUDA_VISIBLE_DEVICES=0 python train.py"}}},
            )
            self.assertEqual(d5["decision"], "ask")

            # Once spec is active, allowed GPU train defers cleanly (no MeLio reason, no auto-approve)
            run_cli(["state", "set", "--stage", "iterate", "--spec", ".melio/specs/s.md"], root)
            d6 = invoke_hook(
                "antigravity",
                "PreToolUse",
                {"workspacePaths": [tmp], "toolCall": {"name": "run_command", "args": {"CommandLine": "CUDA_VISIBLE_DEVICES=0 python train.py"}}},
            )
            self.assertEqual(d6, {"decision": "ask"})

    def test_stop_hook_is_one_shot(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["init"], root)
            # Touch findings.jsonl newer than STATE.md
            import os, time
            f_path = root / ".melio" / "findings.jsonl"
            s_path = root / ".melio" / "STATE.md"
            now = time.time()
            os.utime(s_path, (now - 10, now - 10))
            os.utime(f_path, (now, now))

            out1 = invoke_hook("antigravity", "Stop", {"workspacePaths": [tmp], "terminationReason": "NO_TOOL_CALL"})
            self.assertEqual(out1.get("decision"), "continue")

            # Second stop with unchanged STATE.md must not loop
            out2 = invoke_hook("antigravity", "Stop", {"workspacePaths": [tmp], "terminationReason": "NO_TOOL_CALL"})
            self.assertNotEqual(out2.get("decision"), "continue")

    def test_empty_stdin_and_dissect_rung_gate(self):
        # Empty / whitespace stdin must be handled safely as {}
        res = subprocess.run(
            [sys.executable, str(CLI), "hook", "antigravity", "PreToolUse"],
            input="   \n",
            capture_output=True,
            text=True,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(json.loads(res.stdout), {"decision": "ask"})

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["init"], root)
            run_cli(["state", "set", "--stage", "dissect", "--spec", ".melio/specs/s.md"], root)
            run_cli(["state", "set", "--add-rung", "R1"], root)
            run_cli(["state", "set", "--add-rung", "R2"], root)
            d_early = invoke_hook(
                "antigravity",
                "PreToolUse",
                {"workspacePaths": [tmp], "toolCall": {"name": "run_command", "args": {"CommandLine": "python train.py"}}},
            )
            self.assertEqual(d_early["decision"], "ask")
            self.assertIn("dissect", d_early["reason"])

            run_cli(["state", "set", "--add-rung", "R3"], root)
            d_ready = invoke_hook(
                "antigravity",
                "PreToolUse",
                {"workspacePaths": [tmp], "toolCall": {"name": "run_command", "args": {"CommandLine": "python train.py"}}},
            )
            self.assertEqual(d_ready, {"decision": "ask"})

    def test_polyglot_launcher_runs(self):
        launcher = REPO_ROOT / "hooks" / "run-melio.cmd"
        cmd = (
            ["cmd", "/c", str(launcher), "hook", "antigravity", "PreToolUse"]
            if sys.platform == "win32"
            else ["sh", str(launcher), "hook", "antigravity", "PreToolUse"]
        )
        res = subprocess.run(cmd, input="{}", capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(json.loads(res.stdout), {"decision": "ask"})

    def test_hooks_json_command_runs_in_platform_shell(self):
        hooks_cfg = json.loads((REPO_ROOT / "hooks.json").read_text(encoding="utf-8"))
        cmd_str = hooks_cfg["melio-lifecycle"]["PreToolUse"][0]["hooks"][0]["command"]
        res = subprocess.run(cmd_str, shell=True, cwd=str(REPO_ROOT), input="{}", capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(json.loads(res.stdout), {"decision": "ask"})

    def test_policy_guardrails_hardening(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["init"], root)
            (root / "important_data").mkdir()
            policy_path = root / ".melio" / "policy.json"
            policy = json.loads(policy_path.read_text(encoding="utf-8"))
            policy["allowed_gpus"] = [0, 1]
            policy["protected_paths"] = ["important_data"]
            policy_path.write_text(json.dumps(policy), encoding="utf-8")

            denied_commands = [
                "rm tmp; rm -rf important_data",
                "echo hi\nrm -rf important_data",
                "echo hi\npkill python",
                "rm -rf .",
                r"Remove-Item .\important_data",
                "sudo rm -rf important_data",
                "python run.py --gpus all",
                "python run.py --gpus=all",
                "python run.py --gpu-ids=all",
                "CUDA_VISIBLE_DEVICES=all python run.py",
            ]
            for cmd in denied_commands:
                with self.subTest(cmd=cmd):
                    out = invoke_hook(
                        "antigravity",
                        "PreToolUse",
                        {"workspacePaths": [tmp], "toolCall": {"name": "run_command", "args": {"CommandLine": cmd}}},
                    )
                    self.assertEqual(out["decision"], "deny", f"Expected deny for: {cmd!r}, got {out}")

    def test_malformed_stdin_and_null_args_fail_open(self):
        res_bad_json = subprocess.run(
            [sys.executable, str(CLI), "hook", "antigravity", "PreToolUse"],
            input="{not valid json",
            capture_output=True,
            text=True,
        )
        self.assertEqual(res_bad_json.returncode, 0, res_bad_json.stderr)
        self.assertEqual(json.loads(res_bad_json.stdout), {"decision": "ask"})

        res_bad_session = subprocess.run(
            [sys.executable, str(CLI), "hook", "antigravity", "SessionStart"],
            input="{not valid json",
            capture_output=True,
            text=True,
        )
        self.assertEqual(res_bad_session.returncode, 0, res_bad_session.stderr)
        self.assertEqual(json.loads(res_bad_session.stdout), {})

        out_null_args = invoke_hook(
            "antigravity",
            "PreToolUse",
            {"toolCall": {"args": None}},
        )
        self.assertEqual(out_null_args, {"decision": "ask"})

        out_bad_types = invoke_hook(
            "antigravity",
            "PreToolUse",
            {"workspacePaths": "not-a-list", "toolCall": {"args": {"CommandLine": 123}}},
        )
        self.assertEqual(out_bad_types, {"decision": "ask"})


if __name__ == "__main__":
    unittest.main()
