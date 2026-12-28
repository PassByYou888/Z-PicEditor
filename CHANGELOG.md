# Changelog

## v0.2.1 (2026-12-28)

- Host wrapper (`z-picedit-host.html`): added a fixed top-bar primary「完成并返回」button wired to the embedded `ZPicEditor.finish()`; both finish and cancel now auto-close the editor window after returning to the host (with a success/cancel overlay fallback).
- Host launcher (`scripts/z_picedit_host.py`): opens a dedicated Chromium app window (`--app`, 1440×900) without address bar and suppresses the Chromium API-key infobar (`--test-type`), falling back to the default browser when needed.
- All three ImageEditorPool editors now share the same interactive return loop: PaintFE-LF and LazPaint gained「取消并返回」buttons beside「完成并返回」; PaintFE-LF also exports any live tool preview during host return and shows a host-mode window title.
- Reworked `ImageEditorPool/tests/test_pool_editors_e2e.py` to draw real brush strokes, click the editor's own finish/cancel buttons, verify exported pixels changed, and verify cancel writes no output. Added `tests/test_pascal_host_cancel_e2e.py`.
- Added real screenshots `08_pascal_host_demo_cancelled.png` and `09_z_picedit_host_window.png`.

## v0.2.0 (2026-12-28)

- Added Host Bridge (`host/z-picedit-host`, `scripts/z_picedit_host.py`, `z-picedit-host.html`) implementing the standard `--return-output/--return-meta` protocol for Linux/Pascal hosts.
- Added `pascal/ZPicEditorHost.pas` Pascal/Lazarus bridge unit with executable discovery and meta parsing.
- Registered `z-picedit` as the default editor candidate in `ImageEditorPool` (`iekWeb`), with real Lazarus host E2E verification.
- Added host and Pascal E2E tests (`tests/test_host_bridge.py`, `tests/test_pascal_host_e2e.py`) and screenshots `04`–`07`.
- Added `docs/host-integration.md` and `pascal/README.md`.

## v0.1.0 (2026-12-28)

- First release of Z-PicEditor based on miniPaint 5.0.1.
- Added branded quick bar with Open, Resize, Rotate Left/Right, Flip H/V, Levels, Vibrance.
- Added Finish & Export (PNG/JPG/WEBP) and host `postMessage` return bridge.
- Added local Python launcher with `--open` image support.
- Added stdio MCP server with info, edit, batch edit, and presets tools.
- Added Playwright browser E2E and MCP E2E tests, docs, screenshots, and llms.txt.
