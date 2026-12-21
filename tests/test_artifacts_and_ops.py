import json
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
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


def write_rgb_png(path: Path, width: int, height: int, row_colors: list[tuple[int, int, int]]) -> None:
    """Create a valid 8-bit RGB PNG using Python stdlib only."""
    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    raw = bytearray()
    for y in range(height):
        raw.append(0)  # filter type 0
        r, g, b = row_colors[y]
        for x in range(width):
            # slight variation across x unless color is uniform white (255,255,255)
            if (r, g, b) == (255, 255, 255):
                raw.extend((255, 255, 255))
            else:
                raw.extend(((r + x) % 256, g, b))

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw))) + chunk(b"IEND", b"")
    path.write_bytes(png)


class TestArtifactsAndOps(unittest.TestCase):
    def test_verify_png_catches_blank_grid_row(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            good = root / "good.png"
            bad = root / "bad.png"
            write_rgb_png(good, 8, 8, [(10, 20, 30)] * 8)
            write_rgb_png(bad, 8, 8, [(10, 20, 30)] * 4 + [(255, 255, 255)] * 4)

            r_ok = run_cli(["verify-artifact", str(good), "--grid-rows", "2", "--grid-cols", "1"], root)
            self.assertEqual(r_ok.returncode, 0, r_ok.stderr)

            r_bad = run_cli(["verify-artifact", str(bad), "--grid-rows", "2", "--grid-cols", "1"], root)
            self.assertNotEqual(r_bad.returncode, 0)
            self.assertIn("Blank tile", r_bad.stderr + r_bad.stdout)

    def test_verify_csv_catches_nan_and_empty_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bad_csv = root / "scores.csv"
            bad_csv.write_text("run,hwd\nbase,0.91\nbroken,NaN\n", encoding="utf-8")
            r = run_cli(["verify-artifact", str(bad_csv)], root)
            self.assertNotEqual(r.returncode, 0)

    def test_eta_and_storage_map_and_lessons(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["init"], root)
            log = root / "eval.log"
            log.write_text(
                "2026-12-21T10:00:00 done=10\n"
                "2026-12-21T10:01:00 done=20\n"
                "2026-12-21T10:02:00 done=30\n",
                encoding="utf-8",
            )
            r_eta = run_cli(["eta", str(log), "--done-regex", r"done=(\d+)", "--total", "100"], root)
            self.assertEqual(r_eta.returncode, 0, r_eta.stderr)
            eta_data = json.loads(r_eta.stdout)
            self.assertAlmostEqual(eta_data["rate_per_min"], 10.0, places=2)
            self.assertAlmostEqual(eta_data["eta_minutes"], 7.0, places=2)

            r_sm = run_cli(["storage-map", str(root)], root)
            self.assertEqual(r_sm.returncode, 0, r_sm.stderr)
            sm = json.loads(r_sm.stdout)
            self.assertGreater(sm[0]["free_gb"], 0)

            r_l1 = run_cli(["lesson", "add", "--text", "Always check CFG against baseline sampler", "--source", "F-001"], root)
            self.assertEqual(r_l1.returncode, 0, r_l1.stderr)
            # Duplicate ignored
            run_cli(["lesson", "add", "--text", "Always check CFG against baseline sampler", "--source", "F-002"], root)
            lessons = json.loads((root / ".melio" / "lessons.json").read_text(encoding="utf-8"))
            self.assertEqual(len(lessons), 1)

    def test_verify_formats_without_melio_and_png_filters(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Valid CSV & JSON & JSONL without .melio/
            csv_ok = root / "ok.csv"
            csv_ok.write_text("run,score\nbase,0.91\n", encoding="utf-8")
            r_csv = run_cli(["verify-artifact", "ok.csv"], root)
            self.assertEqual(r_csv.returncode, 0, r_csv.stderr)
            self.assertEqual(json.loads(r_csv.stdout)["rows"], 1)

            json_empty = root / "empty.json"
            json_empty.write_text("{}", encoding="utf-8")
            r_je = run_cli(["verify-artifact", "empty.json"], root)
            self.assertNotEqual(r_je.returncode, 0)

            jsonl_ok = root / "ok.jsonl"
            jsonl_ok.write_text('{"a": 1}\n{"a": 2}\n', encoding="utf-8")
            r_jl = run_cli(["verify-artifact", "ok.jsonl", "--min-rows", "2"], root)
            self.assertEqual(r_jl.returncode, 0, r_jl.stderr)

            # PNG using Sub filter (filter type 1): first pixel (10,20,30), remaining deltas (1,0,0)
            def chunk(tag: bytes, data: bytes) -> bytes:
                crc = zlib.crc32(tag + data) & 0xFFFFFFFF
                return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

            raw = bytearray()
            for _ in range(4):
                raw.append(1)  # Sub filter
                raw.extend((10, 20, 30))
                for _ in range(3):
                    raw.extend((1, 0, 0))
            ihdr = struct.pack(">IIBBBBB", 4, 4, 8, 2, 0, 0, 0)
            sub_png = root / "sub.png"
            sub_png.write_bytes(
                b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw))) + chunk(b"IEND", b"")
            )
            r_png = run_cli(["verify-artifact", "sub.png"], root)
            self.assertEqual(r_png.returncode, 0, r_png.stderr)

            # Interlaced PNG fails with stdlib-only message (no Pillow reference)
            interlaced_ihdr = struct.pack(">IIBBBBB", 4, 4, 8, 2, 0, 0, 1)
            interlaced_png = root / "interlaced.png"
            interlaced_png.write_bytes(
                b"\x89PNG\r\n\x1a\n"
                + chunk(b"IHDR", interlaced_ihdr)
                + chunk(b"IDAT", zlib.compress(bytes(raw)))
                + chunk(b"IEND", b"")
            )
            r_inter = run_cli(["verify-artifact", "interlaced.png"], root)
            self.assertNotEqual(r_inter.returncode, 0)
            self.assertIn("Interlaced PNG is not supported by the stdlib pixel inspector", r_inter.stderr)
            self.assertNotIn("Pillow", r_inter.stderr)

    def test_lesson_list_and_cap_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["init"], root)

            r_empty = run_cli(["lesson", "list"], root)
            self.assertEqual(r_empty.returncode, 0, r_empty.stderr)
            self.assertIn("No lessons", r_empty.stdout)

            for i in range(32):
                r = run_cli(["lesson", "add", "--text", f"Lesson number {i}", "--source", f"F-{i:03d}"], root)
                self.assertEqual(r.returncode, 0, r.stderr)

            lessons = json.loads((root / ".melio" / "lessons.json").read_text(encoding="utf-8"))
            archived = json.loads((root / ".melio" / "lessons_archive.json").read_text(encoding="utf-8"))
            self.assertEqual(len(lessons), 30)
            self.assertEqual(len(archived), 2)
            self.assertEqual(archived[0]["text"], "Lesson number 0")
            self.assertEqual(lessons[-1]["text"], "Lesson number 31")

            r_list = run_cli(["lesson", "list"], root)
            self.assertEqual(r_list.returncode, 0, r_list.stderr)
            self.assertIn("Lesson number 31", r_list.stdout)
            self.assertNotIn("Lesson number 0\n", r_list.stdout)


if __name__ == "__main__":
    unittest.main()
