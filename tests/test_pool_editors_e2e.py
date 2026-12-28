#!/usr/bin/env python3
"""E2E regression: Pascal/Lazarus ImageEditorPool host selects PaintFE-LF and LazPaint from the dropdown.

Requires Linux Xvfb (:99), xdotool, and the built sibling ImageEditorPool/demo/bin/HostEditorDemo.
Z-PicEditor's own Host Bridge + Pascal host E2E lives in tests/test_pascal_host_e2e.py.
"""
from __future__ import annotations

import glob
import json
import os
import signal
import subprocess
import time
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DEMO = Path(os.environ.get(
    "ZPE_PASCAL_HOST_DEMO",
    str(ROOT.parent / "ImageEditorPool/demo/bin/HostEditorDemo"),
))
SAMPLE = ROOT / "tests/assets/sample.png"
DISPLAY = os.environ.get("DISPLAY", ":99")
EDITORS = [
    (1, "paintfe-lf", ["--onlyvisible", "--name", "PaintFE"]),
    (2, "lazpaint", ["--onlyvisible", "--class", "lazpaint"]),
]


def x(*args: str) -> str:
    r = subprocess.run(["xdotool", *args], env=dict(os.environ, DISPLAY=DISPLAY),
                       capture_output=True, text=True)
    return r.stdout.strip()


def wait_search(args: list[str], timeout: float = 20.0) -> str:
    deadline = time.time() + timeout
    while time.time() < deadline:
        out = x("search", *args)
        if out:
            return out.splitlines()[-1]
        time.sleep(0.25)
    raise RuntimeError("window not found: " + " ".join(args))


def clean_outputs() -> None:
    for f in glob.glob("/tmp/editor_pool_*.png") + glob.glob("/tmp/editor_pool_*.meta.json"):
        Path(f).unlink(missing_ok=True)


def run_editor(index: int, editor_id: str, search_args: list[str]) -> dict:
    clean_outputs()
    start_ts = time.time() - 1
    log = Path(f"/tmp/pool_{editor_id}_{os.getpid()}.log")
    proc = subprocess.Popen(
        [str(DEMO), str(SAMPLE)], env=dict(os.environ, DISPLAY=DISPLAY),
        stdout=open(log, "w"), stderr=subprocess.STDOUT, start_new_session=True,
    )
    try:
        wid = wait_search(["--name", "图片编辑器选项池"], 15)
        time.sleep(0.6)
        # Controls panel is at y=568; xdotool window coords include frame offset.
        x("mousemove", "--window", wid, "250", "624", "click", "1")
        time.sleep(0.3)
        for _ in range(index):
            x("key", "Down")
            time.sleep(0.2)
        x("key", "Return")
        time.sleep(0.4)
        x("mousemove", "--window", wid, "654", "624", "click", "1")
        ewin = wait_search(search_args, 25)
        x("windowactivate", "--sync", ewin)
        time.sleep(0.45)
        x("key", "ctrl+Return")

        outpath = None
        deadline = time.time() + 25
        while time.time() < deadline:
            files = [Path(p) for p in glob.glob("/tmp/editor_pool_*.png")
                     if not p.endswith(".meta.json") and Path(p).stat().st_mtime >= start_ts]
            if files and Path(str(files[0]) + ".meta.json").exists() and files[0].stat().st_size > 0:
                outpath = files[0]
                break
            time.sleep(0.25)
        assert outpath is not None, (
            f"{editor_id}: host output missing; log=" + log.read_text(encoding="utf-8", errors="ignore")[:800])
        meta = json.loads(Path(str(outpath) + ".meta.json").read_text(encoding="utf-8"))
        with Image.open(outpath) as im:
            im.load()
            assert im.size == (meta["width"], meta["height"]), (editor_id, im.size, meta)
        assert meta["status"] == "ok", (editor_id, meta)
        assert meta["bytes"] == outpath.stat().st_size, (editor_id, meta, outpath.stat().st_size)
        return meta
    finally:
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except Exception:
            pass
        try:
            proc.wait(timeout=3)
        except Exception:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except Exception:
                pass
        log.unlink(missing_ok=True)
        clean_outputs()


def main() -> int:
    if not DEMO.exists():
        print("SKIP: HostEditorDemo not built at", DEMO)
        return 2
    if not SAMPLE.exists():
        print("SKIP: sample image missing at", SAMPLE)
        return 2
    for index, editor_id, search_args in EDITORS:
        meta = run_editor(index, editor_id, search_args)
        print(f"POOL E2E PASS {editor_id}: status={meta['status']} "
              f"{meta['width']}x{meta['height']} {meta['bytes']}B format={meta['format']}")
    print("POOL EDITORS E2E PASS: paintfe-lf, lazpaint")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())