# Z-PicEditor

Z-PicEditor is a practical everyday image editor built on [miniPaint 5.0.1](https://github.com/viliusle/miniPaint) (MIT). It is designed to be embedded into desktop/host apps and to provide a simple local editing workflow: open image, resize, rotate/flip, basic tone adjustments, and export.

## Highlights

- Branded top quick bar: Open, Resize, Rotate Left/Right, Flip H/V, Levels, Vibrance.
- **Finish & Export** button (PNG/JPG/WEBP). In host mode (`?zhost=1`) it becomes **Finish & Return** and posts `{type:'z-picedit:result', fileName, mime, blob}` to the parent window.
- Retains miniPaint editing capabilities: layers, selections, brushes, crop, filters, history.
- **MCP stdio server** (Pillow): info, single image edit, batch edit, presets.
- Local static server; images never leave the machine.

## Quick Start

```bash
python3 scripts/z_picedit.py --open tests/assets/sample.png
python3 mcp/z_picedit_mcp.py
```

## Host Integration

Load `index.html?zhost=1` in a WebView/iframe, then listen for `z-picedit:result` messages. The page exposes `window.miniPaint` (open/export/save) and `window.ZPicEditor` (quick actions, exportBlob, exportDataURL, finish).

## Build & Test

```bash
npm ci && npm run build
python3 tests/test_mcp.py
python3 tests/test_web_e2e.py
```

## Docs

See `docs/PRODUCT.md`, `docs/DESIGN.md`, `docs/UI_DESIGN.md`, `docs/verification.md`, `docs/architecture.md`, and `llms.txt`.

## License

MIT. Upstream miniPaint by Vilius L.; see `MIT-LICENSE.txt`.
