#!/usr/bin/env python3
"""Real browser E2E for Z-PicEditor web UI (Playwright + Chromium)."""
from __future__ import annotations

import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PORT = 8791


def wait_http(url: str, timeout: float = 15.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1) as r:
                if r.status == 200:
                    return
        except Exception:
            time.sleep(0.25)
    raise RuntimeError(f"server did not start: {url}")


def main() -> int:
    server = subprocess.Popen(
        [sys.executable, str(ROOT / "scripts/z_picedit.py"), "--port", str(PORT),
         "--no-browser", "--open", str(ROOT / "tests/assets/sample.png")],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )
    try:
        wait_http(f"http://127.0.0.1:{PORT}/index.html")
        shots = ROOT / "docs/screenshots"
        shots.mkdir(parents=True, exist_ok=True)
        out_png = ROOT / "tests/assets/_e2e_export.png"
        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path="/usr/local/bin/chromium", headless=True,
                args=["--no-sandbox", "--disable-gpu"])
            ctx = browser.new_context(viewport={"width": 1440, "height": 900}, accept_downloads=True)
            page = ctx.new_page()
            errors: list[str] = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(f"http://127.0.0.1:{PORT}/index.html?open=1", wait_until="load")
            page.wait_for_selector("#zpe-finish", timeout=15000)
            page.wait_for_timeout(1200)
            assert "Z-PicEditor" in page.title(), page.title()
            assert page.evaluate("canvas_minipaint.width") == 960
            button_texts = page.locator("#zpe-quickbar button").all_inner_texts()
            for label in ("打开图片", "调整大小", "↶ 左转", "↷ 右转", "⇄ 水平翻转", "⇅ 垂直翻转", "色阶", "自然饱和度"):
                assert label in button_texts, label
            page.screenshot(path=str(shots / "01_z_picedit_initial.png"))

            page.get_by_role("button", name="调整大小").click()
            page.wait_for_selector("#pop_data_width")
            page.wait_for_timeout(250)
            page.screenshot(path=str(shots / "02_z_picedit_resize_dialog.png"))
            page.fill("#pop_data_width", "480")
            page.locator(".popup button", has_text="Ok").click()
            page.wait_for_timeout(1200)
            dims = page.evaluate("({w:canvas_minipaint.width,h:canvas_minipaint.height})")
            assert dims == {"w": 480, "h": 320}, dims
            page.get_by_role("button", name="⇄ 水平翻转").click()
            page.wait_for_timeout(400)
            page.screenshot(path=str(shots / "03_z_picedit_after_edit.png"))

            with page.expect_download(timeout=15000) as dl:
                page.click("#zpe-finish")
            dl.value.save_as(str(out_png))
            assert dl.value.suggested_filename.startswith("z-picedit-export")
            data_url = page.evaluate("window.ZPicEditor.exportDataURL('PNG')")
            assert data_url.startswith("data:image/png;base64,")
            page.evaluate("window.ZPicEditor.toast('导出完成测试')")
            page.wait_for_timeout(200)
            assert not errors, errors
            browser.close()
        with Image.open(out_png) as im:
            assert im.size == (480, 320), im.size
        out_png.unlink(missing_ok=True)
        print("WEB E2E PASS: load/open/quickbar/resize/flip/export/download/title")
        return 0
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()


if __name__ == "__main__":
    raise SystemExit(main())
