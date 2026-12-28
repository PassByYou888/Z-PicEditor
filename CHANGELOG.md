# Changelog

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
