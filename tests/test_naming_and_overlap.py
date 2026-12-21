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


class TestNamingAndOverlap(unittest.TestCase):
    def test_config_diff_run_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["init"], root)
            base = '{"res": 64, "vae": "sd15", "sampler": {"cfg": 2}}'
            mod = '{"res": 128, "vae": "sd35", "sampler": {"cfg": 1}}'

            r = run_cli(["run", "name", "--baseline", base, "--run", mod, "--prefix", "Authors"], root)
            self.assertEqual(r.returncode, 0, r.stderr)
            name = r.stdout.strip()
            self.assertTrue(name.startswith("Authors-"))
            self.assertIn("res128", name)
            self.assertIn("vaesd35", name)
            self.assertIn("cfg1", name)

            r_same = run_cli(["run", "name", "--baseline", base, "--run", base, "--prefix", "Authors"], root)
            self.assertEqual(r_same.stdout.strip(), "Authors-baseline")

    def test_dataset_overlap_detects_leakage_and_tags_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["init"], root)
            train_ids = root / "train_writers.txt"
            eval_ids = root / "eval_writers.txt"
            train_ids.write_text("w01\nw02\nw03\nw04\n", encoding="utf-8")
            eval_ids.write_text("w03\nw04\nw05\n", encoding="utf-8")

            run_cli(["dataset", "register", "train_a", "--role", "train", "--path", "train_writers.txt"], root)
            run_cli(["dataset", "register", "dev_a", "--role", "dev", "--path", "eval_writers.txt"], root)

            r_ov = run_cli(["dataset", "overlap", "train_a", "dev_a"], root)
            self.assertEqual(r_ov.returncode, 0, r_ov.stderr)
            payload = json.loads(r_ov.stdout)
            self.assertEqual(payload["overlap_count"], 2)
            self.assertAlmostEqual(payload["overlap_rate"], 2 / 3, places=3)

            reg = json.loads((root / ".melio" / "registry.json").read_text(encoding="utf-8"))
            self.assertEqual(reg["datasets"]["dev_a"]["overlap_audits"][0]["overlap_count"], 2)

    def test_run_name_without_melio_dir_and_many_diffs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "base.json").write_text('{"a": 1, "b": 2, "c": 3, "d": 4, "e": 5}', encoding="utf-8")
            (root / "mod.json").write_text('{"a": 10, "b": 20, "c": 30, "d": 40, "e": 50}', encoding="utf-8")

            r = run_cli(["run", "name", "--baseline", "base.json", "--run", "mod.json"], root)
            self.assertEqual(r.returncode, 0, r.stderr)
            name = r.stdout.strip()
            self.assertTrue(name.startswith("Base-"))
            self.assertIn("plus1_", name)

            r_inline = run_cli(["run", "name", "--baseline", '{"k": 1}', "--run", '{"k": 2}'], root)
            self.assertEqual(r_inline.returncode, 0, r_inline.stderr)
            self.assertEqual(r_inline.stdout.strip(), "Base-k2")

            r_no_root = subprocess.run(
                [sys.executable, str(CLI), "run", "name", "--baseline", "base.json", "--run", "mod.json"],
                cwd=str(root),
                capture_output=True,
                text=True,
            )
            self.assertEqual(r_no_root.returncode, 0, r_no_root.stderr)
            self.assertEqual(r_no_root.stdout.strip(), name)

    def test_overlap_csv_jsonl_and_key_file_overrides(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["init"], root)
            (root / "train_dir").mkdir()
            (root / "dev_dir").mkdir()
            (root / "train.csv").write_text("id,label\ns1,0\ns2,1\ns3,0\n", encoding="utf-8")
            (root / "dev.jsonl").write_text('{"writer_id": "s2"}\n{"writer_id": "s4"}\n', encoding="utf-8")

            run_cli(["dataset", "register", "tr", "--role", "train", "--path", "train_dir"], root)
            run_cli(["dataset", "register", "dv", "--role", "dev", "--path", "dev_dir"], root)

            r_ov = run_cli(
                ["dataset", "overlap", "tr", "dv", "--key-file-a", "train.csv", "--key-file-b", "dev.jsonl"],
                root,
            )
            self.assertEqual(r_ov.returncode, 0, r_ov.stderr)
            payload = json.loads(r_ov.stdout)
            self.assertEqual(payload["overlap_count"], 1)
            self.assertEqual(payload["sample_overlaps"], ["s2"])
            self.assertAlmostEqual(payload["overlap_rate"], 0.5, places=3)

            (root / "score.json").write_text('{"loss": 0.42}\n', encoding="utf-8")
            run_cli(["metric", "register", "loss", "--impl", "eval/loss.py", "--direction", "min"], root)
            run_cli(["eval-hash", "compute", "--metric", "loss", "--config", '{"step": 100}', "--lock"], root)
            r_score = run_cli(
                [
                    "run",
                    "score",
                    "--run",
                    "Base-step100",
                    "--metric",
                    "loss",
                    "--dataset",
                    "dv",
                    "--score",
                    "0.42",
                    "--evidence",
                    "score.json",
                ],
                root,
            )
            self.assertEqual(r_score.returncode, 0, r_score.stderr)
            results_md = (root / ".melio" / "RESULTS.md").read_text(encoding="utf-8")
            self.assertIn("CONTAMINATED: 1 overlaps vs tr", results_md)

    def test_overlap_skips_empty_and_null_keys_in_csv_and_jsonl(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["init"], root)
            (root / "train.csv").write_text(" writer_id ,label\n,0\n   ,1\na1,0\na2,1\n", encoding="utf-8")
            (root / "dev.csv").write_text(" writer_id ,label\n,0\n\tb1,1\nb2,0\n", encoding="utf-8")
            (root / "train.jsonl").write_text(
                '{"id": null}\n{"id": ""}\n{"id": "   "}\n{"id": "x1"}\n',
                encoding="utf-8",
            )
            (root / "dev.jsonl").write_text(
                '{"id": null}\n{"id": ""}\n{"id": "y1"}\n',
                encoding="utf-8",
            )

            run_cli(["dataset", "register", "tr_csv", "--role", "train", "--path", "train.csv"], root)
            run_cli(["dataset", "register", "dv_csv", "--role", "dev", "--path", "dev.csv"], root)
            r_csv = run_cli(["dataset", "overlap", "tr_csv", "dv_csv"], root)
            self.assertEqual(r_csv.returncode, 0, r_csv.stderr)
            p_csv = json.loads(r_csv.stdout)
            self.assertEqual(p_csv["overlap_count"], 0)
            self.assertEqual(p_csv["train_count"], 2)
            self.assertEqual(p_csv["eval_count"], 2)

            run_cli(["dataset", "register", "tr_jl", "--role", "train", "--path", "train.jsonl"], root)
            run_cli(["dataset", "register", "dv_jl", "--role", "dev", "--path", "dev.jsonl"], root)
            r_jl = run_cli(["dataset", "overlap", "tr_jl", "dv_jl"], root)
            self.assertEqual(r_jl.returncode, 0, r_jl.stderr)
            p_jl = json.loads(r_jl.stdout)
            self.assertEqual(p_jl["overlap_count"], 0)
            self.assertEqual(p_jl["train_count"], 1)
            self.assertEqual(p_jl["eval_count"], 1)


if __name__ == "__main__":
    unittest.main()
