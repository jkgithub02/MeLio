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


class TestRegistryAndResults(unittest.TestCase):
    def test_eval_hash_stale_invalidation_and_test_pick_block(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["init"], root)

            ev = root / "score.json"
            ev.write_text('{"hwd": 0.917}\n', encoding="utf-8")
            (root / "dev_data").mkdir()
            (root / "test_data").mkdir()

            self.assertEqual(
                run_cli(["dataset", "register", "casia_dev", "--role", "dev", "--path", "dev_data"], root).returncode,
                0,
            )
            self.assertEqual(
                run_cli(["dataset", "register", "icdar_test", "--role", "test", "--path", "test_data"], root).returncode,
                0,
            )
            self.assertEqual(
                run_cli(
                    [
                        "metric",
                        "register",
                        "official_hwd",
                        "--impl",
                        "eval/hwd.py",
                        "--direction",
                        "min",
                        "--floor",
                        "0.212",
                        "--ceiling",
                        "1.213",
                        "--ref-name",
                        "TGC-Diff",
                        "--ref-expected",
                        "0.630",
                        "--ref-reproduced",
                        "0.630",
                    ],
                    root,
                ).returncode,
                0,
            )

            r_h1 = run_cli(
                ["eval-hash", "compute", "--metric", "official_hwd", "--config", '{"cfg": 2}', "--lock"],
                root,
            )
            self.assertEqual(r_h1.returncode, 0, r_h1.stderr)
            h1 = r_h1.stdout.strip()
            self.assertEqual(len(h1), 12)

            # Pick on dev succeeds
            r_dev = run_cli(
                [
                    "run",
                    "score",
                    "--run",
                    "Authors-CFG2",
                    "--metric",
                    "official_hwd",
                    "--dataset",
                    "casia_dev",
                    "--score",
                    "1.108",
                    "--evidence",
                    "score.json",
                    "--pick",
                ],
                root,
            )
            self.assertEqual(r_dev.returncode, 0, r_dev.stderr)

            # Pick on test MUST FAIL
            r_test_pick = run_cli(
                [
                    "run",
                    "score",
                    "--run",
                    "Authors-CFG2",
                    "--metric",
                    "official_hwd",
                    "--dataset",
                    "icdar_test",
                    "--score",
                    "1.050",
                    "--evidence",
                    "score.json",
                    "--pick",
                ],
                root,
            )
            self.assertNotEqual(r_test_pick.returncode, 0)

            # Lock a new eval hash -> old pick becomes STALE
            r_h2 = run_cli(
                ["eval-hash", "compute", "--metric", "official_hwd", "--config", '{"cfg": 1}', "--lock"],
                root,
            )
            self.assertEqual(r_h2.returncode, 0, r_h2.stderr)
            h2 = r_h2.stdout.strip()
            self.assertNotEqual(h1, h2)

            r_dev2 = run_cli(
                [
                    "run",
                    "score",
                    "--run",
                    "Authors-CFG1",
                    "--metric",
                    "official_hwd",
                    "--dataset",
                    "casia_dev",
                    "--score",
                    "0.917",
                    "--evidence",
                    "score.json",
                    "--pick",
                ],
                root,
            )
            self.assertEqual(r_dev2.returncode, 0, r_dev2.stderr)

            results_md = (root / ".melio" / "RESULTS.md").read_text(encoding="utf-8")
            # Separate tables per eval_hash, floor/ceiling/reference rows, STALE marker on old pick
            self.assertIn(f"eval_hash `{h1}`", results_md)
            self.assertIn(f"eval_hash `{h2}`", results_md)
            self.assertIn("[STALE]", results_md)
            self.assertIn("[Floor]", results_md)
            self.assertIn("[Ceiling]", results_md)
            self.assertIn("[Reference: TGC-Diff]", results_md)

    def test_results_render_filters_and_config_file_eval_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["init"], root)

            ev = root / "score.json"
            ev.write_text('{"score": 0.5}\n', encoding="utf-8")
            (root / "dev_data").mkdir()
            (root / "test_data").mkdir()
            cfg_file = root / "eval_cfg.json"
            cfg_file.write_text('{"steps": 30, "seed": 42}\n', encoding="utf-8")

            run_cli(["dataset", "register", "dev_ds", "--role", "dev", "--path", "dev_data"], root)
            run_cli(["dataset", "register", "test_ds", "--role", "test", "--path", "test_data"], root)
            run_cli(["metric", "register", "hwd", "--impl", "eval/hwd.py", "--direction", "min"], root)
            run_cli(["metric", "register", "cer", "--impl", "eval/cer.py", "--direction", "min"], root)

            h_hwd = run_cli(
                ["eval-hash", "compute", "--metric", "hwd", "--config", "eval_cfg.json", "--lock"],
                root,
            ).stdout.strip()
            h_cer = run_cli(
                ["eval-hash", "compute", "--metric", "cer", "--config", '{"steps": 30}'],
                root,
            ).stdout.strip()

            self.assertEqual(
                run_cli(
                    [
                        "run",
                        "score",
                        "--run",
                        "R-hwd",
                        "--metric",
                        "hwd",
                        "--dataset",
                        "dev_ds",
                        "--score",
                        "0.80",
                        "--evidence",
                        "score.json",
                    ],
                    root,
                ).returncode,
                0,
            )
            self.assertEqual(
                run_cli(
                    [
                        "run",
                        "score",
                        "--run",
                        "R-cer",
                        "--metric",
                        "cer",
                        "--dataset",
                        "test_ds",
                        "--score",
                        "0.12",
                        "--evidence",
                        "score.json",
                        "--eval-hash",
                        h_cer,
                    ],
                    root,
                ).returncode,
                0,
            )

            r_filtered = run_cli(["results", "render", "--metric", "cer", "--eval-hash", h_cer], root)
            self.assertEqual(r_filtered.returncode, 0, r_filtered.stderr)
            self.assertIn("R-cer", r_filtered.stdout)
            self.assertIn("[DIAGNOSIS-ONLY: test set]", r_filtered.stdout)
            self.assertNotIn("R-hwd", r_filtered.stdout)
            self.assertNotIn(h_hwd, r_filtered.stdout)

            # Full RESULTS.md on disk remains complete after filtered render
            full_md = (root / ".melio" / "RESULTS.md").read_text(encoding="utf-8")
            self.assertIn("R-hwd", full_md)
            self.assertIn("R-cer", full_md)

    def test_direction_aware_floor_and_ceiling_labels_for_max_metric(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["init"], root)
            ev = root / "acc.json"
            ev.write_text('{"accuracy": 0.875}\n', encoding="utf-8")
            (root / "dev_data").mkdir()

            run_cli(["dataset", "register", "val_ds", "--role", "dev", "--path", "dev_data"], root)
            r_m = run_cli(
                [
                    "metric",
                    "register",
                    "accuracy",
                    "--impl",
                    "eval/acc.py",
                    "--direction",
                    "max",
                    "--floor",
                    "0.100",
                    "--ceiling",
                    "0.990",
                ],
                root,
            )
            self.assertEqual(r_m.returncode, 0, r_m.stderr)
            r_h = run_cli(
                ["eval-hash", "compute", "--metric", "accuracy", "--config", '{"split": "val"}', "--lock"],
                root,
            )
            self.assertEqual(r_h.returncode, 0, r_h.stderr)
            r_s = run_cli(
                [
                    "run",
                    "score",
                    "--run",
                    "Base-v1",
                    "--metric",
                    "accuracy",
                    "--dataset",
                    "val_ds",
                    "--score",
                    "0.875",
                    "--evidence",
                    "acc.json",
                ],
                root,
            )
            self.assertEqual(r_s.returncode, 0, r_s.stderr)

            results_md = (root / ".melio" / "RESULTS.md").read_text(encoding="utf-8")
            self.assertIn("**[Floor]** (negative control)", results_md)
            self.assertIn("**[Ceiling]** (positive control)", results_md)


if __name__ == "__main__":
    unittest.main()
