#!/usr/bin/env python3
"""E2E regression: Pascal/Lazarus ImageEditorPool interactive GUI host flow.

Covers the two native editors (PaintFE-LF and LazPaint) in the pool:
  * select the editor from the Lazarus host dropdown and click「编辑图片」
  * the real GUI editor window opens (interactive canvas, not a headless API)
  * draw a real brush stroke with the mouse/keyboard
  * click the editor's own「完成并返回」button -> host receives changed pixels
  * open again, draw, click「取消并返回」-> meta cancelled, no output image

Z-PicEditor is covered by Z-PicEditor/tests/test_pascal_host_e2e.py and
tests/test_pascal_host_cancel_e2e.py (Chromium Host Bridge + Pascal host).

Requires Linux Xvfb (:99), xdotool, ImageMagick import, Pillow/numpy, and the
built HostEditorDemo + bundled editor binaries.
"""
from __future__ import annotations

import glob
import json
import os
import signal
import subprocess
import time
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DEMO = Path(os.environ.get("HOST_EDITOR_DEMO", str(ROOT / "demo/bin/HostEditorDemo")))
SAMPLE = ROOT.parent / "Z-PicEditor/tests/assets/sample.png"
SHOTS = ROOT / "docs/screenshots"
DISPLAY = os.environ.get("DISPLAY", ":99")
PAINTFE_SEARCH = ["--onlyvisible", "--name", "PaintFE"]
LAZPAINT_SEARCH = ["--onlyvisible", "--class", "lazpaint"]


def x(*args: str) -> str:
    r = subprocess.run(["xdotool", *args], env=dict(os.environ, DISPLAY=DISPLAY),
                       capture_output=True, text=True)
    return r.stdout.strip()


def wait_search(args: list[str], timeout: float = 20.0, min_width: int = 0) -> str:
    deadline = time.time() + timeout
    while time.time() < deadline:
        out = x("search", *args)
        for wid in reversed(out.splitlines()):
            if min_width:
                geo = x("getwindowgeometry", "--shell", wid)
                d = dict(line.split("=", 1) for line in geo.splitlines() if "=" in line)
                try:
                    if int(d.get("WIDTH", "0")) < min_width:
                        continue
                except ValueError:
                    continue
            return wid
        time.sleep(0.25)
    raise RuntimeError("window not found: " + " ".join(args))


def clean_outputs() -> None:
    for f in glob.glob("/tmp/editor_pool_*.png") + glob.glob("/tmp/editor_pool_*.meta.json"):
        Path(f).unlink(missing_ok=True)


def screenshot(wid: str, dest: Path | str) -> None:
    subprocess.check_call(["import", "-window", wid, str(dest)],
                          env=dict(os.environ, DISPLAY=DISPLAY))


def open_editor(index: int, editor_id: str, search_args: list[str],
                min_width: int = 0) -> tuple[subprocess.Popen, str, str, float, Path]:
    """Launch HostEditorDemo, select option, click 编辑图片, wait for GUI window."""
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
        x("windowactivate", "--sync", wid)
        x("windowraise", wid)
        time.sleep(0.25)
        # Combo box: click, move to first entry, then choose index deterministically.
        x("mousemove", "--window", wid, "250", "624", "click", "1")
        time.sleep(0.5)
        x("key", "Home")
        time.sleep(0.15)
        for _ in range(index):
            x("key", "Down")
            time.sleep(0.2)
        x("key", "Return")
        time.sleep(0.4)
        x("mousemove", "--window", wid, "654", "624", "click", "1")
        ewin = wait_search(search_args, 25, min_width=min_width)
        x("windowactivate", "--sync", ewin)
        x("windowraise", ewin)
        time.sleep(1.0)
        return proc, wid, ewin, start_ts, log
    except Exception:
        stop_proc(proc)
        raise


def stop_proc(proc: subprocess.Popen) -> None:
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


def wait_output(start_ts: float, timeout: float = 25.0) -> Path:
    deadline = time.time() + timeout
    while time.time() < deadline:
        files = [Path(p) for p in glob.glob("/tmp/editor_pool_*.png")
                 if not p.endswith(".meta.json") and Path(p).stat().st_mtime >= start_ts]
        if files and Path(str(files[0]) + ".meta.json").exists() and files[0].stat().st_size > 0:
            return files[0]
        time.sleep(0.25)
    raise AssertionError("host output missing")


def wait_meta(meta_pattern: str, start_ts: float, timeout: float = 15.0) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        hits = [Path(p) for p in glob.glob(meta_pattern) if Path(p).stat().st_mtime >= start_ts]
        if hits:
            return json.loads(hits[0].read_text(encoding="utf-8"))
        time.sleep(0.2)
    raise AssertionError("meta not produced")


def drag(win: str, x1: int, y1: int, x2: int, y2: int, steps: int = 20) -> None:
    x("mousemove", "--window", win, str(x1), str(y1))
    x("mousedown", "1")
    time.sleep(0.1)
    for i in range(1, steps + 1):
        px = round(x1 + (x2 - x1) * i / steps)
        py = round(y1 + (y2 - y1) * i / steps)
        x("mousemove", "--window", win, str(px), str(py))
        time.sleep(0.03)
    time.sleep(0.1)
    x("mouseup", "1")
    time.sleep(0.8)


def changed_pixels(out_path: Path) -> int:
    a = np.array(Image.open(SAMPLE).convert("RGB"))
    b = np.array(Image.open(out_path).convert("RGB"))
    assert a.shape == b.shape, (a.shape, b.shape)
    return int((a != b).any(axis=2).sum())


def assert_ok_output(out_path: Path, label: str) -> dict:
    meta = json.loads(Path(str(out_path) + ".meta.json").read_text(encoding="utf-8"))
    assert meta["status"] == "ok", (label, meta)
    assert meta["bytes"] == out_path.stat().st_size, (label, meta, out_path.stat().st_size)
    with Image.open(out_path) as im:
        im.load()
        assert im.size == (960, 640), (label, im.size)
    return meta


def paintfe_finish() -> None:
    proc, wid, ewin, start_ts, log = open_editor(1, "paintfe-lf", PAINTFE_SEARCH, min_width=1000)
    try:
        x("key", "b")  # PaintFE: B = Brush
        time.sleep(0.4)
        drag(ewin, 450, 300, 650, 400)
        screenshot(ewin, SHOTS / "04_paintfe_host_editor.png")
        x("mousemove", "--window", ewin, "182", "46", "click", "1")  # 完成并返回
        out = wait_output(start_ts)
        meta = assert_ok_output(out, "paintfe-lf")
        diff = changed_pixels(out)
        assert diff > 1000, f"paintfe-lf: exported image did not include the brush stroke ({diff} px)"
        time.sleep(0.8)
        screenshot(wid, SHOTS / "05_host_demo_after_return_paintfe.png")
        print(f"POOL E2E PASS paintfe-lf finish: status={meta['status']} "
              f"{meta['width']}x{meta['height']} {meta['bytes']}B changed={diff}px")
    finally:
        stop_proc(proc)
        log.unlink(missing_ok=True)
        clean_outputs()


def paintfe_cancel() -> None:
    proc, wid, ewin, start_ts, log = open_editor(1, "paintfe-lf", PAINTFE_SEARCH, min_width=1000)
    try:
        x("key", "b")
        time.sleep(0.3)
        drag(ewin, 450, 300, 560, 350, steps=10)
        x("mousemove", "--window", ewin, "279", "46", "click", "1")  # 取消并返回
        meta = wait_meta("/tmp/editor_pool_*.png.meta.json", start_ts)
        assert meta["status"] == "cancelled", meta
        assert not glob.glob("/tmp/editor_pool_*.png"), "paintfe-lf cancel must not write an output image"
        print("POOL E2E PASS paintfe-lf cancel: status=cancelled")
    finally:
        stop_proc(proc)
        log.unlink(missing_ok=True)
        clean_outputs()


def lazpaint_finish() -> None:
    proc, wid, ewin, start_ts, log = open_editor(2, "lazpaint", LAZPAINT_SEARCH, min_width=500)
    try:
        time.sleep(0.5)
        x("mousemove", "--window", ewin, "200", "300", "click", "1")
        time.sleep(0.2)
        x("key", "b")  # LazPaint: B = Brush
        time.sleep(0.4)
        drag(ewin, 90, 150, 290, 250)
        screenshot(ewin, SHOTS / "02_lazpaint_host_editor.png")
        x("mousemove", "--window", ewin, "150", "41", "click", "1")  # 完成并返回
        out = wait_output(start_ts)
        meta = assert_ok_output(out, "lazpaint")
        diff = changed_pixels(out)
        assert diff > 1000, f"lazpaint: exported image did not include the brush stroke ({diff} px)"
        time.sleep(0.8)
        screenshot(wid, SHOTS / "03_host_demo_after_return.png")
        print(f"POOL E2E PASS lazpaint finish: status={meta['status']} "
              f"{meta['width']}x{meta['height']} {meta['bytes']}B changed={diff}px")
    finally:
        stop_proc(proc)
        log.unlink(missing_ok=True)
        clean_outputs()


def lazpaint_cancel() -> None:
    proc, wid, ewin, start_ts, log = open_editor(2, "lazpaint", LAZPAINT_SEARCH, min_width=500)
    try:
        time.sleep(0.4)
        x("mousemove", "--window", ewin, "200", "300", "click", "1")
        x("key", "b")
        time.sleep(0.3)
        drag(ewin, 90, 150, 170, 190, steps=10)
        x("mousemove", "--window", ewin, "40", "41", "click", "1")  # 取消并返回
        meta = wait_meta("/tmp/editor_pool_*.png.meta.json", start_ts)
        assert meta["status"] == "cancelled", meta
        assert not glob.glob("/tmp/editor_pool_*.png"), "lazpaint cancel must not write an output image"
        print("POOL E2E PASS lazpaint cancel: status=cancelled")
    finally:
        stop_proc(proc)
        log.unlink(missing_ok=True)
        clean_outputs()


def main() -> int:
    if not DEMO.exists():
        print("SKIP: HostEditorDemo not built at", DEMO)
        return 2
    if not SAMPLE.exists():
        print("SKIP: sample image missing at", SAMPLE)
        return 2
    SHOTS.mkdir(parents=True, exist_ok=True)
    paintfe_finish()
    paintfe_cancel()
    lazpaint_finish()
    lazpaint_cancel()
    print("POOL INTERACTIVE GUI E2E PASS: paintfe-lf + lazpaint (finish/cancel)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
