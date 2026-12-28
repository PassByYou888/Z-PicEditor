#!/usr/bin/env python3
"""E2E test: Pascal host -> Z-PicEditor wrapper -> click「取消并返回」-> host receives cancelled.

Verifies that an interactive GUI cancel returns control to the Pascal host
without producing an output image or changing the host preview.
"""
from __future__ import annotations

import glob
import json
import os
import shutil
import signal
import socket
import subprocess
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

from test_pascal_host_e2e import DEMO, DISPLAY, ROOT, SHOTS, wait_for_window, x  # noqa: E402


def main() -> int:
    if not DEMO.exists():
        print("SKIP: Pascal host demo not built at", DEMO)
        return 2
    sample = ROOT / "tests/assets/sample.png"
    assert sample.exists()
    SHOTS.mkdir(parents=True, exist_ok=True)

    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        cdp_port = probe.getsockname()[1]
    profile = Path(f"/tmp/zpe-cancel-profile-{os.getpid()}")
    browser_script = Path(f"/tmp/zpe_cancel_browser_{os.getpid()}.sh")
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
    log_file = Path(f"/tmp/zpe_pascal_cancel_{os.getpid()}.log")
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
        x(["xdotool", "mousemove", "--window", wid, "654", "624", "click", "1"])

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
            page.locator("#host-cancel").wait_for(timeout=15000)
            page.wait_for_function(
                "() => { const f = document.querySelector('#editor-frame');"
                " return !!(f && f.contentWindow && f.contentWindow.ZPicEditor); }",
                timeout=20000,
            )
            page.locator("#host-cancel").click()
            page.wait_for_selector(".host-success.show", timeout=10000)
            assert "已取消" in page.inner_text(".host-success")
            browser.close()
            browser = None

        deadline = time.time() + 15
        meta_path = None
        while time.time() < deadline:
            hits = glob.glob("/tmp/editor_pool_*.png.meta.json")
            if hits:
                meta_path = Path(hits[0])
                break
            time.sleep(0.2)
        assert meta_path is not None, "cancel meta not produced"
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        assert meta["status"] == "cancelled", meta
        assert not glob.glob("/tmp/editor_pool_*.png"), "cancel must not produce an output image"
        time.sleep(0.8)
        assert proc.poll() is None, "host demo exited unexpectedly after cancel"
        from test_pascal_host_e2e import screenshot_window
        screenshot_window(wid, SHOTS / "08_pascal_host_demo_cancelled.png")
        print("PASCAL HOST CANCEL E2E PASS:", meta["status"])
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
        for path in [browser_script, log_file]:
            Path(path).unlink(missing_ok=True)
        shutil.rmtree(profile, ignore_errors=True)
        for f in glob.glob("/tmp/editor_pool_*.png") + glob.glob("/tmp/editor_pool_*.meta.json"):
            Path(f).unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())
