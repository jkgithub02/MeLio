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


class TestFindings(unittest.TestCase):
    def test_verified_requires_existing_nonempty_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["init"], root)

            # Missing evidence file must fail
            r_missing = run_cli(
                [
                    "finding",
                    "add",
                    "--kind",
                    "finding",
                    "--status",
                    "verified",
                    "--claim",
                    "CFG=1 beats CFG=2",
                    "--evidence",
                    "logs/missing.txt",
                ],
                root,
            )
            self.assertNotEqual(r_missing.returncode, 0)

            # Empty evidence file must fail
            empty_log = root / "empty.txt"
            empty_log.write_text("", encoding="utf-8")
            r_empty = run_cli(
                [
                    "finding",
                    "add",
                    "--kind",
                    "finding",
                    "--status",
                    "verified",
                    "--claim",
                    "CFG=1 beats CFG=2",
                    "--evidence",
                    str(empty_log),
                ],
                root,
            )
            self.assertNotEqual(r_empty.returncode, 0)

    def test_continuous_dated_log_and_retraction_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["init"], root)
            ev1 = root / "ev1.log"
            ev1.write_text("HWD=0.917\n", encoding="utf-8")
            ev2 = root / "ev2.log"
            ev2.write_text("spacing shifted by threshold 128\n", encoding="utf-8")

            r_h = run_cli(
                [
                    "finding",
                    "add",
                    "--kind",
                    "hypothesis",
                    "--status",
                    "open",
                    "--claim",
                    "CFG=2 degrades ink tone",
                    "--date",
                    "2026-12-21",
                ],
                root,
            )
            self.assertEqual(r_h.returncode, 0, r_h.stderr)
            self.assertIn("H-001", r_h.stdout)

            r_f = run_cli(
                [
                    "finding",
                    "add",
                    "--kind",
                    "finding",
                    "--status",
                    "verified",
                    "--claim",
                    "KEEP_TONE alone improves HWD by 0.08",
                    "--evidence",
                    "ev1.log",
                    "--cmd",
                    "python eval.py --keep-tone",
                    "--hypothesis",
                    "H-001",
                    "--rung",
                    "R6-inference-sweep",
                    "--date",
                    "2026-12-21",
                ],
                root,
            )
            self.assertEqual(r_f.returncode, 0, r_f.stderr)
            self.assertIn("F-001", r_f.stdout)

            # Retract on a later date
            r_ret = run_cli(
                [
                    "finding",
                    "retract",
                    "F-001",
                    "--reason",
                    "Confounded by pitch threshold 128",
                    "--evidence",
                    "ev2.log",
                    "--date",
                    "2026-12-22",
                ],
                root,
            )
            self.assertEqual(r_ret.returncode, 0, r_ret.stderr)
            self.assertIn("R-001", r_ret.stdout)

            md = (root / ".melio" / "FINDINGS.md").read_text(encoding="utf-8")
            # Both dates appear in continuous chronological order
            idx_21 = md.find("## 2026-12-21")
            idx_22 = md.find("## 2026-12-22")
            self.assertGreater(idx_21, -1)
            self.assertGreater(idx_22, idx_21)
            # Original line struck through with pointer, new retraction appended under 2026-12-22
            self.assertIn("~~KEEP_TONE alone improves HWD by 0.08~~", md)
            self.assertIn("retracted 2026-12-22 -> R-001", md)
            self.assertIn("R-001", md[idx_22:])
            self.assertIn("Confounded by pitch threshold 128", md[idx_22:])

            # Retracting twice fails
            r_ret2 = run_cli(["finding", "retract", "F-001", "--reason", "dup"], root)
            self.assertNotEqual(r_ret2.returncode, 0)

            # Retracting a retraction entry (R-001) fails
            r_ret_r = run_cli(["finding", "retract", "R-001", "--reason", "cannot retract retraction"], root)
            self.assertNotEqual(r_ret_r.returncode, 0)

    def test_finding_list_filters_by_status_and_since(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["init"], root)
            ev1 = root / "ev1.log"
            ev1.write_text("metric=0.95\n", encoding="utf-8")

            r_h = run_cli(
                [
                    "finding",
                    "add",
                    "--kind",
                    "hypothesis",
                    "--status",
                    "open",
                    "--claim",
                    "Early hypothesis",
                    "--date",
                    "2026-12-20",
                ],
                root,
            )
            self.assertEqual(r_h.returncode, 0, r_h.stderr)

            r_f = run_cli(
                [
                    "finding",
                    "add",
                    "--kind",
                    "finding",
                    "--status",
                    "verified",
                    "--claim",
                    "Later verified finding",
                    "--evidence",
                    "ev1.log",
                    "--date",
                    "2026-12-22",
                ],
                root,
            )
            self.assertEqual(r_f.returncode, 0, r_f.stderr)

            r_status = run_cli(["finding", "list", "--status", "verified"], root)
            self.assertEqual(r_status.returncode, 0, r_status.stderr)
            self.assertIn("F-001", r_status.stdout)
            self.assertNotIn("H-001", r_status.stdout)

            r_since = run_cli(["finding", "list", "--since", "2026-12-21"], root)
            self.assertEqual(r_since.returncode, 0, r_since.stderr)
            self.assertIn("F-001", r_since.stdout)
            self.assertNotIn("H-001", r_since.stdout)


if __name__ == "__main__":
    unittest.main()
