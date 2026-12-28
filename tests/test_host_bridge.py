#!/usr/bin/env python3
"""E2E test for the Z-PicEditor Pascal host bridge (host wrapper + iframe + return protocol)."""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def start_host(output: Path, meta: Path, timeout: float = 30.0) -> tuple[subprocess.Popen, str]:
    proc = subprocess.Popen(
        [sys.executable, str(ROOT / "scripts/z_picedit_host.py"),
         str(ROOT / "tests/assets/sample.png"),
         "--return-output", str(output), "--return-meta", str(meta),
         "--no-browser", "--timeout", str(int(timeout))],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )
    url = None
    deadline = time.time() + 10
    assert proc.stdout is not None
    lines: list[str] = []
    while time.time() < deadline:
        line = proc.stdout.readline()
        if not line:
            if proc.poll() is not None:
                break
            time.sleep(0.05)
            continue
        lines.append(line)
        m = re.search(r"URL:\s*(http://\S+)", line)
        if m:
            url = m.group(1)
            break
    if not url:
        proc.kill()
        raise RuntimeError("host did not print URL: " + "".join(lines))
    return proc, url


def main() -> int:
    out_dir = ROOT / "tests/assets"
    out_png = out_dir / "_zpe_host_e2e.png"
    meta_json = out_dir / "_zpe_host_e2e.meta.json"
    cancel_png = out_dir / "_zpe_host_cancel.png"
    cancel_meta = out_dir / "_zpe_host_cancel.meta.json"
    for p in (out_png, meta_json, cancel_png, cancel_meta):
        p.unlink(missing_ok=True)

    shots = ROOT / "docs/screenshots"
    shots.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path="/usr/local/bin/chromium", headless=True,
            args=["--no-sandbox", "--disable-gpu"])
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        errors: list[str] = []
        page.on("pageerror", lambda e: errors.append(str(e)))

        # ---- ok flow ----
        proc, url = start_host(out_png, meta_json)
        try:
            page.goto(url, wait_until="load")
            frame_el = page.wait_for_selector("#editor-frame", timeout=15000)
            editor = page.frame_locator("#editor-frame")
            editor.locator("#zpe-finish").wait_for(timeout=15000)
            frame = frame_el.content_frame()
            assert frame is not None
            frame.wait_for_function("() => window.ZApp && window.ZApp.GUI && canvas_minipaint && canvas_minipaint.width === 960", timeout=20000)
            page.wait_for_timeout(600)
            assert "Pascal" in page.title(), page.title()
            page.screenshot(path=str(shots / "04_z_picedit_host_editor.png"))

            editor.get_by_role("button", name="调整大小").click()
            editor.locator("#pop_data_width").wait_for(timeout=10000)
            editor.locator("#pop_data_width").fill("480")
            editor.locator(".popup button", has_text="Ok").click()
            frame.wait_for_function("() => canvas_minipaint.width === 480 && canvas_minipaint.height === 320", timeout=15000)
            editor.get_by_role("button", name="⇄ 水平翻转").click()
            page.wait_for_timeout(300)
            editor.locator("#zpe-finish").click()
            page.wait_for_selector(".host-success.show", timeout=15000)
            page.wait_for_timeout(300)
            assert "已返回" in page.inner_text(".host-success"), page.inner_text(".host-success")
            page.screenshot(path=str(shots / "05_z_picedit_host_returned.png"))
            rc = proc.wait(timeout=20)
            assert rc == 0, f"host exit code {rc}"
        finally:
            if proc.poll() is None:
                proc.kill()
            proc.wait(timeout=5)

        meta = json.loads(meta_json.read_text(encoding="utf-8"))
        assert meta["status"] == "ok", meta
        assert meta["format"] == "png", meta
        assert meta["width"] == 480 and meta["height"] == 320, meta
        assert out_png.exists() and out_png.stat().st_size == meta["bytes"], meta
        with Image.open(out_png) as im:
            assert im.size == (480, 320), im.size

        # ---- cancel flow ----
        proc, url = start_host(cancel_png, cancel_meta)
        try:
            page.goto(url, wait_until="load")
            page.wait_for_selector("#editor-frame", timeout=15000)
            editor = page.frame_locator("#editor-frame")
            editor.locator("#zpe-finish").wait_for(timeout=15000)
            page.click("#host-cancel")
            page.wait_for_timeout(500)
            rc = proc.wait(timeout=20)
            assert rc == 0, f"cancel host exit code {rc}"
        finally:
            if proc.poll() is None:
                proc.kill()
            proc.wait(timeout=5)
        cmeta = json.loads(cancel_meta.read_text(encoding="utf-8"))
        assert cmeta["status"] == "cancelled", cmeta
        assert not cancel_png.exists(), "cancelled flow must not create output image"

        assert not errors, errors
        browser.close()

    for p in (out_png, meta_json, cancel_png, cancel_meta):
        p.unlink(missing_ok=True)
    print("HOST BRIDGE E2E PASS: ok resize/flip/return/480x320 + cancel/no-output")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())