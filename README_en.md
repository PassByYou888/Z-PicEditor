# Z-PicEditor

Z-PicEditor is a practical everyday image editor built on [miniPaint 5.0.1](https://github.com/viliusle/miniPaint) (MIT). It is a dual-mode independent tool project: use it directly as a standalone editor to open, edit and save images, or invoke it as an API/host-callable editor embedded into another app.

## Highlights

- Branded top quick bar: Open, Resize, Rotate Left/Right, Flip H/V, Levels, Vibrance.
- **Finish & Save / Finish & Return** button (PNG/JPG/WEBP). Standalone mode saves via download (`Ctrl+S`); in host mode (`?zhost=1`) it becomes **Finish & Return** and posts `{type:'z-picedit:result', fileName, mime, blob}` to the parent window.
- **Interactive host window**: the host-located window opens as a dedicated Chromium app window with a fixed top bar containing **Finish & Return** and **Cancel & Return**; returning writes the image/meta and closes the window automatically.
- Retains miniPaint editing capabilities: layers, selections, brushes, crop, filters, history.
- **Pascal/Lazarus host bridge**: `host/z-picedit-host` + `pascal/ZPicEditorHost.pas` using the standard `--return-output/--return-meta` protocol, with no WebKit dependency.
- **MCP stdio server** (Pillow): info, single image edit, batch edit, presets.
- Local static server; images never leave the machine.

## Quick Start

Standalone tool (Linux/macOS; on Windows double-click `z-piceditor.cmd`):

```bash
./z-piceditor tests/assets/sample.png
# or
python3 scripts/z_picedit.py --open tests/assets/sample.png
```

The launcher prefers a dedicated Chromium app window (1440×900, no address bar) and falls back to the default browser; pass `--no-app` to force a normal browser tab. In standalone mode, edit and click **Finish & Save** (or `Ctrl+S`).

API / host-callable mode: run the Host Bridge or WebView integration below, or start the MCP server:

```bash
python3 mcp/z_picedit_mcp.py
```

## Host Integration

### Option A: Host Bridge (Pascal/Lazarus and Linux hosts)

```bash
host/z-picedit-host <source.png> --return-output /tmp/out.png --return-meta /tmp/out.png.meta.json
```

Click **Finish & Return** to write the edited image and `status=ok` meta and auto-close the editor window; click **Cancel & Return** to write `status=cancelled` without an output file. Pascal hosts can use `pascal/ZPicEditorHost.pas`, or register the editor in `ImageEditorPool` (`z-picedit`). See `docs/host-integration.md` and screenshots `04`–`09`.

### Option B: iframe / WebView

Load `index.html?zhost=1` in a WebView/iframe, then listen for `z-picedit:result` messages. The page exposes `window.miniPaint` (open/export/save) and `window.ZPicEditor` (quick actions, exportBlob, exportDataURL, finish).

## Build & Test

```bash
npm ci && npm run build
python3 tests/test_mcp.py
python3 tests/test_web_e2e.py
python3 tests/test_host_bridge.py
DISPLAY=:99.0 python3 tests/test_pascal_host_e2e.py
DISPLAY=:99.0 python3 tests/test_pascal_host_cancel_e2e.py
python3 ../ImageEditorPool/tests/test_pool_editors_e2e.py
```

## Docs

See `docs/PRODUCT.md`, `docs/DESIGN.md`, `docs/UI_DESIGN.md`, `docs/verification.md`, `docs/architecture.md`, and `llms.txt`.

## License

MIT. Upstream miniPaint by Vilius L.; see `MIT-LICENSE.txt`.
