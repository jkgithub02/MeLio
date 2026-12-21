import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CLI = REPO_ROOT / "scripts" / "melio.py"


def run_cli(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(CLI), "--root", str(cwd), *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
    )


class TestStateAndInit(unittest.TestCase):
    def test_init_creates_expected_layout_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            res = run_cli(["init", "--name", "demo-proj"], root)
            self.assertEqual(res.returncode, 0, res.stderr)
            melio_dir = root / ".melio"
            for rel in [
                "state.json",
                "STATE.md",
                "findings.jsonl",
                "FINDINGS.md",
                "registry.json",
                "RESULTS.md",
                "policy.json",
                "lessons.json",
                "LESSONS.md",
            ]:
                self.assertTrue((melio_dir / rel).is_file(), f"Missing {rel}")
            self.assertTrue((melio_dir / "specs").is_dir())
            self.assertTrue((melio_dir / "plans").is_dir())

            # Mutate state and verify second init does not clobber
            res2 = run_cli(["state", "set", "--stage", "frame", "--scope", "study"], root)
            self.assertEqual(res2.returncode, 0, res2.stderr)
            res3 = run_cli(["init"], root)
            self.assertEqual(res3.returncode, 0, res3.stderr)
            state = json.loads((melio_dir / "state.json").read_text(encoding="utf-8"))
            self.assertEqual(state["stage"], "frame")
            self.assertEqual(state["scope"], "study")

    def test_state_transitions_jobs_and_80_line_cap(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["init", "--name", "cap-test"], root)

            res = run_cli(
                [
                    "state",
                    "set",
                    "--stage",
                    "iterate",
                    "--scope",
                    "campaign",
                    "--spec",
                    ".melio/specs/2026-12-21-test-spec.md",
                    "--plan",
                    ".melio/plans/2026-12-21-test-plan.md",
                    "--eval-hash",
                    "abc123def456",
                    "--add-hypothesis",
                    "H-001",
                    "--add-decision",
                    "Confirm dev split freeze",
                    "--next",
                    "Run parity probe on dev",
                ],
                root,
            )
            self.assertEqual(res.returncode, 0, res.stderr)

            # Add 40 jobs to force the 80-line cap
            for i in range(40):
                r = run_cli(
                    [
                        "state",
                        "job-add",
                        "--id",
                        f"job-{i:02d}",
                        "--pid",
                        str(1000 + i),
                        "--gpus",
                        "0",
                        "--cmd",
                        f"python run_{i}.py",
                        "--eta",
                        "12m",
                    ],
                    root,
                )
                self.assertEqual(r.returncode, 0, r.stderr)

            md = (root / ".melio" / "STATE.md").read_text(encoding="utf-8")
            lines = md.splitlines()
            self.assertLessEqual(len(lines), 80, f"STATE.md exceeded 80 lines: {len(lines)}")
            self.assertIn("iterate", md)
            self.assertIn("abc123def456", md)

            r_done = run_cli(["state", "job-done", "--id", "job-00"], root)
            self.assertEqual(r_done.returncode, 0, r_done.stderr)
            state = json.loads((root / ".melio" / "state.json").read_text(encoding="utf-8"))
            self.assertEqual(len(state["running_jobs"]), 39)

    def test_invalid_stage_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["init"], root)
            res = run_cli(["state", "set", "--stage", "bogus"], root)
            self.assertNotEqual(res.returncode, 0)

    def test_multiline_next_step_enforces_physical_80_line_cap(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["init", "--name", "multiline-cap"], root)
            long_next = "\n".join(f"step-line-{i}" for i in range(90))
            res = run_cli(["state", "set", "--next", long_next], root)
            self.assertEqual(res.returncode, 0, res.stderr)
            md = (root / ".melio" / "STATE.md").read_text(encoding="utf-8")
            self.assertLessEqual(len(md.splitlines()), 80)
            self.assertIn("step-line-0 step-line-1", md)


if __name__ == "__main__":
    unittest.main()
