from __future__ import annotations

import csv
import json
import struct
import zlib
from pathlib import Path


def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def _decode_png_stdlib(data: bytes) -> tuple[int, int, int, list[bytes]]:
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("Invalid PNG signature")
    pos = 8
    width = height = bit_depth = color_type = 0
    idat = bytearray()
    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        ctype = data[pos + 4 : pos + 8]
        chunk = data[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR":
            width, height, bit_depth, color_type, _, _, interlace = struct.unpack(">IIBBBBB", chunk)
            if interlace != 0:
                raise ValueError("Interlaced PNG is not supported by the stdlib pixel inspector")
        elif ctype == b"IDAT":
            idat.extend(chunk)
        elif ctype == b"IEND":
            break
    if width <= 0 or height <= 0:
        raise ValueError("PNG missing valid IHDR dimensions")
    bpp_map = {0: 1, 2: 3, 4: 2, 6: 4}
    if bit_depth != 8 or color_type not in bpp_map:
        return width, height, 0, []
    bpp = bpp_map[color_type]
    raw = zlib.decompress(bytes(idat))
    stride = width * bpp
    rows: list[bytes] = []
    prev = bytearray(stride)
    idx = 0
    for _ in range(height):
        ftype = raw[idx]
        idx += 1
        scan = bytearray(raw[idx : idx + stride])
        idx += stride
        if ftype == 1:
            for i in range(bpp, stride):
                scan[i] = (scan[i] + scan[i - bpp]) & 0xFF
        elif ftype == 2:
            for i in range(stride):
                scan[i] = (scan[i] + prev[i]) & 0xFF
        elif ftype == 3:
            for i in range(stride):
                left = scan[i - bpp] if i >= bpp else 0
                scan[i] = (scan[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:
            for i in range(stride):
                left = scan[i - bpp] if i >= bpp else 0
                up = prev[i]
                ul = prev[i - bpp] if i >= bpp else 0
                scan[i] = (scan[i] + _paeth(left, up, ul)) & 0xFF
        rows.append(bytes(scan))
        prev = scan
    return width, height, bpp, rows


def _is_tile_uniform(rows: list[bytes], bpp: int, x0: int, x1: int, y0: int, y1: int) -> bool:
    first = rows[y0][x0 * bpp : (x0 + 1) * bpp]
    for y in range(y0, y1):
        row = rows[y]
        for x in range(x0, x1):
            if row[x * bpp : (x + 1) * bpp] != first:
                return False
    return True


def verify_artifact(path: Path, min_rows: int = 1, grid_rows: int = 0, grid_cols: int = 0) -> dict:
    """Verify non-empty, structurally valid PNG/CSV/TSV/JSON/JSONL or generic file artifacts."""
    if not path.is_file():
        raise FileNotFoundError(f"Artifact not found: {path}")
    size = path.stat().st_size
    if size == 0:
        raise ValueError(f"Artifact is empty (0 bytes): {path}")

    suffix = path.suffix.lower()
    if suffix == ".png":
        width, height, bpp, rows = _decode_png_stdlib(path.read_bytes())
        if bpp > 0 and rows:
            if _is_tile_uniform(rows, bpp, 0, width, 0, height):
                raise ValueError(f"Blank/uniform PNG image detected: {path}")
            if grid_rows > 0 and grid_cols > 0:
                tile_h = max(1, height // grid_rows)
                tile_w = max(1, width // grid_cols)
                for r in range(grid_rows):
                    for c in range(grid_cols):
                        y0, y1 = r * tile_h, min(height, (r + 1) * tile_h)
                        x0, x1 = c * tile_w, min(width, (c + 1) * tile_w)
                        if y0 >= y1 or x0 >= x1:
                            continue
                        if _is_tile_uniform(rows, bpp, x0, x1, y0, y1):
                            raise ValueError(f"Blank tile detected at row {r + 1}, col {c + 1} in {path}")
        return {"ok": True, "kind": "png", "width": width, "height": height, "bytes": size}

    if suffix in (".csv", ".tsv"):
        delim = "\t" if suffix == ".tsv" else ","
        with path.open("r", encoding="utf-8", newline="") as fh:
            rows_csv = list(csv.reader(fh, delimiter=delim))
        if len(rows_csv) < min_rows + 1:
            raise ValueError(f"CSV has fewer than {min_rows} data rows: {path}")
        ncols = len(rows_csv[0])
        for idx, row in enumerate(rows_csv[1:], start=2):
            if len(row) != ncols:
                raise ValueError(f"Inconsistent column count at line {idx} in {path}")
            if all(not cell.strip() for cell in row):
                raise ValueError(f"Blank row at line {idx} in {path}")
            for cell in row:
                low = cell.strip().lower()
                if low in ("nan", "+nan", "-nan", "inf", "+inf", "-inf"):
                    raise ValueError(f"Invalid numeric value '{cell}' at line {idx} in {path}")
        return {"ok": True, "kind": "csv", "rows": len(rows_csv) - 1, "cols": ncols, "bytes": size}

    if suffix == ".json":
        obj = json.loads(path.read_text(encoding="utf-8"))
        if obj in ({}, [], None):
            raise ValueError(f"JSON artifact is empty: {path}")
        return {"ok": True, "kind": "json", "bytes": size}

    if suffix == ".jsonl":
        lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if len(lines) < min_rows:
            raise ValueError(f"JSONL has fewer than {min_rows} lines: {path}")
        for ln in lines:
            json.loads(ln)
        return {"ok": True, "kind": "jsonl", "rows": len(lines), "bytes": size}

    return {"ok": True, "kind": "file", "bytes": size}
