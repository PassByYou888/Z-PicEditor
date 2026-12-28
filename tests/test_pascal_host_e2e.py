#!/usr/bin/env python3
"""E2E test: Pascal/Lazarus ImageEditorPool host -> Z-PicEditor host bridge -> return -> host preview refresh.

Prerequisites (Linux Xvfb):
  - DISPLAY (default :99.0) is available
  - ImageEditorPool/demo/bin/HostEditorDemo has been built
  - xdotool + ImageMagick import are installed
  - Playwright Python and /usr/local/bin/chromium are available
"""
from __future__ import annotations

import glob
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DEMO = Path(os.environ.get(
    "ZPE_PASCAL_HOST_DEMO",
    str(ROOT.parent / "ImageEditorPool/demo/bin/HostEditorDemo"),
))
DISPLAY = os.environ.get("DISPLAY", ":99.0")
SHOTS = ROOT / "docs/screenshots"


def x(cmd: list[str], **kw) -> str:
    env = dict(os.environ, DISPLAY=DISPLAY)
    return subprocess.check_output(cmd, text=True, env=env, **kw).strip()


def wait_for_window(title_part: str, timeout: float = 10.0) -> str:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            out = x(["xdotool", "search", "--name", title_part])
        except subprocess.CalledProcessError:
            out = ""
        if out.strip():
            return out.strip().splitlines()[0]
        time.sleep(0.2)
    raise RuntimeError("window not found: " + title_part)


def screenshot_window(wid: str, dest: Path) -> None:
    x(["import", "-window", wid, str(dest)])


def wait_frame_expr(page, expr: str, timeout: float = 20.0):
    deadline = time.time() + timeout
    last: object = None
    while time.time() < deadline:
        try:
            el = page.query_selector("#editor-frame")
            fr = el.content_frame() if el else None
            if fr is not None and fr.evaluate(expr):
                return fr
            last = fr.url if fr is not None else "no iframe"
        except Exception as exc:
            last = str(exc)
        time.sleep(0.2)
    raise RuntimeError(f"frame condition timeout: {expr} ({last})")


def main() -> int:
    if not DEMO.exists():
        print("SKIP: Pascal host demo not built at", DEMO)
        return 2
    SHOTS.mkdir(parents=True, exist_ok=True)
    sample = ROOT / "tests/assets/sample.png"
    assert sample.exists()

    # dedicated browser launcher: headless Chromium with a private CDP port
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        cdp_port = probe.getsockname()[1]
    profile = Path(f"/tmp/zpe-cdp-profile-{os.getpid()}")
    browser_script = Path(f"/tmp/zpe_browser_cdp_{os.getpid()}.sh")
    browser_script.write_text(
        "#!/bin/sh\n"
        f"exec /usr/local/bin/chromium --headless=new --no-sandbox --disable-gpu "
        f"--remote-debugging-port={cdp_port} --user-data-dir={profile} "
        "--window-size=1440,900 --hide-scrollbars \"$1\"\n",
        encoding="utf-8",
    )
    browser_script.chmod(0o755)
    for old in glob.glob("/tmp/editor_pool_*.png") + glob.glob("/tmp/editor_pool_*.meta.json"):
        Path(old).unlink(missing_ok=True)

    env = dict(os.environ, DISPLAY=DISPLAY, BROWSER=str(browser_script))
    log_file = Path(f"/tmp/zpe_pascal_demo_{os.getpid()}.log")
    proc = subprocess.Popen(
        [str(DEMO), str(sample)],
        env=env, stdout=open(log_file, "w"), stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    start_ts = time.time() - 1
    browser = None
    try:
        wid = wait_for_window("图片编辑器选项池")
        time.sleep(0.6)
        x(["xdotool", "windowactivate", "--sync", wid])
        x(["xdotool", "windowraise", wid])
        time.sleep(0.2)
        screenshot_window(wid, SHOTS / "06_pascal_host_demo_initial.png")

        # click「编辑图片」button in the Lazarus demo
        x(["xdotool", "mousemove", "--window", wid, "654", "624", "click", "1"])

        # wait for wrapper to open our CDP browser
        deadline = time.time() + 15
        while time.time() < deadline:
            try:
                import urllib.request
                urllib.request.urlopen(f"http://127.0.0.1:{cdp_port}/json/version", timeout=1).read()
                break
            except Exception:
                time.sleep(0.2)
        else:
            raise RuntimeError("host bridge browser did not start")

        with sync_playwright() as p:
            browser = p.chromium.connect_over_cdp(f"http://127.0.0.1:{cdp_port}")
            page = None
            for _ in range(50):
                for candidate in browser.contexts[0].pages:
                    if "z-picedit-host" in candidate.url:
                        page = candidate
                        break
                if page:
                    break
                time.sleep(0.2)
            assert page is not None, [c.url for c in browser.contexts[0].pages]
            editor = page.frame_locator("#editor-frame")
            editor.locator("#zpe-finish").wait_for(timeout=15000)
            frame = wait_frame_expr(
                page,
                "() => !!(window.ZApp && window.ZApp.GUI && canvas_minipaint && canvas_minipaint.width === 960)",
                timeout=20)
            editor.get_by_role("button", name="调整大小").click()
            editor.locator("#pop_data_width").wait_for(timeout=10000)
            editor.locator("#pop_data_width").fill("480")
            editor.locator(".popup button", has_text="Ok").click()
            wait_frame_expr(
                page,
                "() => !!(canvas_minipaint && canvas_minipaint.width === 480 && canvas_minipaint.height === 320)",
                timeout=15)
            editor.get_by_role("button", name="⇄ 水平翻转").click()
            page.wait_for_timeout(300)
            page.locator("#host-finish").click()
            page.wait_for_selector(".host-success.show", timeout=15000)
            assert "已返回" in page.inner_text(".host-success")
            browser.close()
            browser = None

        # wait for Pascal host to receive meta + refresh preview
        deadline = time.time() + 15
        output = None
        while time.time() < deadline:
            files = [Path(p) for p in glob.glob("/tmp/editor_pool_*.png")
                     if not p.endswith(".meta.json") and Path(p).stat().st_mtime >= start_ts]
            if files and files[0].stat().st_size > 0 and Path(str(files[0]) + ".meta.json").exists():
                output = files[0]
                try:
                    with Image.open(output) as im:
                        im.load()
                    break
                except Exception:
                    pass
            time.sleep(0.2)
        assert output is not None, "host output not produced"
        meta = json.loads(Path(str(output) + ".meta.json").read_text(encoding="utf-8"))
        assert meta["status"] == "ok", meta
        assert meta["width"] == 480 and meta["height"] == 320, meta
        assert meta["bytes"] == output.stat().st_size, meta

        time.sleep(1.0)
        screenshot_window(wid, SHOTS / "07_pascal_host_demo_after_return.png")
        print("PASCAL HOST E2E PASS:", output, meta["width"], meta["height"], meta["bytes"])
        return 0
    finally:
        if browser is not None:
            try:
                browser.close()
            except Exception:
                pass
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
        try:
            proc.wait(timeout=3)
        except Exception:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except Exception:
                pass
        # cleanup spawned browser/profile and temp outputs
        for p in [browser_script, log_file]:
            Path(p).unlink(missing_ok=True)
        shutil.rmtree(profile, ignore_errors=True)
        for f in glob.glob("/tmp/editor_pool_*.png") + glob.glob("/tmp/editor_pool_*.meta.json"):
            Path(f).unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())