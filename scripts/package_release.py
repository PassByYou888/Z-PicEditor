#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the Z-PicEditor portable release zip with deterministic contents."""
from __future__ import annotations

import argparse
import hashlib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INCLUDE_FILES = [
    "index.html",
    "z-picedit.css",
    "z-picedit.js",
    "README.md",
    "README_en.md",
    "CHANGELOG.md",
    "PLATFORM_COMPATIBILITY.md",
    "llms.txt",
    "pmmake.pms",
    "MIT-LICENSE.txt",
    "package.json",
    "package-lock.json",
]
INCLUDE_DIRS = [
    "dist",
    "images",
    "scripts",
    "mcp",
    "docs",
    "tests/assets",
]
SKIP_SUFFIXES = {".pyc"}
SKIP_NAMES = {"__pycache__", "_e2e_export.png", ".DS_Store"}


def add_path(zf: zipfile.ZipFile, path: Path, arc_prefix: str) -> None:
    if path.is_dir():
        for child in sorted(path.iterdir()):
            if child.name in SKIP_NAMES or child.suffix in SKIP_SUFFIXES:
                continue
            add_path(zf, child, arc_prefix + "/" + child.name)
    elif path.is_file():
        if path.name in SKIP_NAMES or path.suffix in SKIP_SUFFIXES:
            return
        zf.write(path, arc_prefix)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="0.1.0")
    ap.add_argument("--out-dir", default=str(ROOT / "release" / "dist"))
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_zip = out_dir / f"Z-PicEditor-{args.version}-portable.zip"
    prefix = "Z-PicEditor"

    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for rel in INCLUDE_FILES:
            p = ROOT / rel
            if p.exists():
                zf.write(p, f"{prefix}/{rel}")
        for rel in INCLUDE_DIRS:
            p = ROOT / rel
            if p.exists():
                add_path(zf, p, f"{prefix}/{rel}")

    data = out_zip.read_bytes()
    sha = hashlib.sha256(data).hexdigest().upper()
    print(f"created {out_zip}")
    print(f"bytes={len(data)}")
    print(f"sha256={sha}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())