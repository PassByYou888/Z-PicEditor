#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Z-PicEditor Pascal host bridge.

Implements the shared ImageEditorPool return protocol:
    z-picedit-host <source-image> --return-output <out> --return-meta <meta.json>

It serves a small host wrapper page that embeds Z-PicEditor in an iframe with
?zhost=1&open=1, receives the `z-picedit:result` postMessage from the editor,
saves the returned Blob to --return-output and writes the standard meta JSON.
"""
from __future__ import annotations

import argparse
import http.server
import json
import mimetypes
import os
import socketserver
import struct
import subprocess
import sys
import threading
import time
import urllib.parse
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def image_size(path: Path) -> tuple[int, int]:
    try:
        from PIL import Image  # type: ignore
        with Image.open(path) as im:
            return int(im.width), int(im.height)
    except Exception:
        pass
    try:
        data = path.read_bytes()[:32]
        if data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR":
            w, h = struct.unpack(">II", data[16:24])
            return int(w), int(h)
    except Exception:
        pass
    return 0, 0


def parse_image_bytes_size(data: bytes) -> tuple[int, int]:
    if len(data) >= 24 and data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR":
        w, h = struct.unpack(">II", data[16:24])
        return int(w), int(h)
    try:
        from io import BytesIO
        from PIL import Image  # type: ignore
        with Image.open(BytesIO(data)) as im:
            return int(im.width), int(im.height)
    except Exception:
        return 0, 0


def format_from_name(name: str) -> str:
    ext = Path(name).suffix.lower().lstrip(".")
    if ext in ("jpg", "jpeg"):
        return "jpg"
    if ext in ("webp", "png", "bmp", "gif", "tif", "tiff"):
        return ext
    return ext or "png"


def write_meta(meta_path: Path | None, payload: dict) -> None:
    if meta_path is None:
        return
    meta_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = meta_path.with_name(meta_path.name + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, meta_path)


def base_meta(source: Path, output: Path | None, status: str, message: str = "") -> dict:
    return {
        "version": "1.0",
        "status": status,
        "output": str(output) if output is not None else "",
        "source": str(source),
        "format": "",
        "width": 0,
        "height": 0,
        "bytes": 0,
        "message": message,
        "unix_ms": int(time.time() * 1000),
    }


class HostState:
    def __init__(self, source: Path, output: Path, meta: Path | None):
        self.source = source
        self.output = output
        self.meta = meta
        self.done = threading.Event()
        self.lock = threading.Lock()
        self.result_bytes: bytes | None = None
        self.result_name = "edited.png"
        self.result_mime = "image/png"
        self.cancelled = False
        self.ready = threading.Event()


class HostHandler(http.server.SimpleHTTPRequestHandler):
    state: HostState

    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".js": "application/javascript",
        ".mjs": "application/javascript",
        ".css": "text/css",
        ".wasm": "application/wasm",
        ".onnx": "application/octet-stream",
    }

    def log_message(self, fmt, *args):
        if os.environ.get("Z_PICEDIT_VERBOSE") == "1":
            super().log_message(fmt, *args)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def _send_json(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _path_only(self) -> str:
        return urllib.parse.urlsplit(self.path).path

    def do_GET(self):
        path = self._path_only()
        st = self.state
        if path in ("/", "/host.html", "/z-picedit-host.html"):
            host_page = ROOT / "z-picedit-host.html"
            data = host_page.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        if path == "/__zpe_info__":
            w, h = image_size(st.source)
            self._send_json({
                "name": st.source.name,
                "width": w,
                "height": h,
                "path": str(st.source),
            })
            return
        if path == "/__zopen__/current":
            data = st.source.read_bytes()
            ctype = mimetypes.guess_type(str(st.source))[0] or "application/octet-stream"
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        super().do_GET()

    def do_POST(self):
        path = self._path_only()
        st = self.state
        if path == "/__zpe_result__":
            try:
                length = int(self.headers.get("Content-Length", "0") or "0")
            except ValueError:
                length = 0
            if length <= 0:
                self._send_json({"ok": False, "error": "empty body"}, 400)
                return
            data = self.rfile.read(length)
            name_raw = self.headers.get("X-ZPE-Filename", "edited.png")
            try:
                name = urllib.parse.unquote(name_raw)
            except Exception:
                name = name_raw
            name = Path(name).name or "edited.png"
            w, h = parse_image_bytes_size(data)
            with st.lock:
                st.result_bytes = data
                st.result_name = name
                st.result_mime = self.headers.get("Content-Type", "application/octet-stream")
            self._send_json({
                "ok": True,
                "fileName": name,
                "bytes": len(data),
                "width": w,
                "height": h,
            })
            try:
                self.wfile.flush()
            except Exception:
                pass
            st.done.set()
            return
        if path == "/__zpe_cancel__":
            length = int(self.headers.get("Content-Length", "0") or "0")
            if length > 0:
                self.rfile.read(length)
            st.cancelled = True
            self._send_json({"ok": True, "cancelled": True})
            try:
                self.wfile.flush()
            except Exception:
                pass
            st.done.set()
            return
        self.send_error(404, "not found")


class ThreadingServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def is_chromium_family(executable: str) -> bool:
    name = Path(executable).name.lower()
    return any(token in name for token in (
        "chromium", "chrome", "google-chrome", "msedge", "microsoft-edge",
    ))


def find_system_chromium() -> str | None:
    import shutil
    candidates = [
        "chromium", "chromium-browser", "google-chrome", "google-chrome-stable",
        "microsoft-edge", "microsoft-edge-stable",
    ]
    if os.name == "nt":
        drive = os.environ.get("SystemDrive", "C:") + os.sep
        pf = os.environ.get("ProgramFiles", os.path.join(drive, "Program Files"))
        pf86 = os.environ.get("ProgramFiles(x86)", os.path.join(drive, "Program Files (x86)"))
        candidates += [
            os.path.join(pf, "Google", "Chrome", "Application", "chrome.exe"),
            os.path.join(pf86, "Google", "Chrome", "Application", "chrome.exe"),
            os.path.join(pf86, "Microsoft", "Edge", "Application", "msedge.exe"),
            os.path.join(pf, "Microsoft", "Edge", "Application", "msedge.exe"),
        ]
    for item in candidates:
        found = shutil.which(item) if not os.path.isabs(item) else (item if os.path.exists(item) else None)
        if found:
            return found
    return None


def open_browser(url: str, browser: str | None) -> None:
    """Open the editor as a dedicated window (Chromium app mode when available)."""
    target = browser or find_system_chromium()
    if target:
        try:
            if is_chromium_family(target):
                subprocess.Popen(
                    [
                        target,
                        f"--app={url}",
                        "--window-size=1440,900",
                        "--no-first-run",
                        "--disable-infobars",
                        "--test-type",
                        "--disable-features=TranslateUI",
                    ],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            else:
                # Custom launcher (tests pass a shell wrapper); keep URL as the single argument.
                subprocess.Popen([target, url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return
        except OSError:
            pass
    try:
        # Without a Chromium-family browser, ask for a new browser window.
        webbrowser.open(url, new=1)
    except Exception:
        pass


def main() -> int:
    parser = argparse.ArgumentParser(description="Z-PicEditor host bridge (ImageEditorPool protocol)")
    parser.add_argument("source", help="source image path")
    parser.add_argument("--return-output", required=False, default="", help="output image path")
    parser.add_argument("--return-meta", required=False, default="", help="meta JSON path")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--browser", default=os.environ.get("BROWSER"), help="browser executable to use")
    parser.add_argument("--no-browser", action="store_true", help="do not open a browser")
    parser.add_argument("--timeout", type=float, default=900.0, help="seconds to wait for editor result")
    args = parser.parse_args()

    source = Path(args.source).expanduser().resolve()
    output = Path(args.return_output).expanduser().resolve() if args.return_output else None
    meta = Path(args.return_meta).expanduser().resolve() if args.return_meta else None

    if not source.exists() or not source.is_file():
        payload = base_meta(source, output, "error", f"source image not found: {source}")
        write_meta(meta, payload)
        print(f"[Z-PicEditor Host] error: source not found: {source}", file=sys.stderr)
        return 2
    if output is None or meta is None:
        print("[Z-PicEditor Host] error: --return-output and --return-meta are required", file=sys.stderr)
        return 2

    state = HostState(source, output, meta)
    handler = type("BoundHostHandler", (HostHandler,), {"state": state})
    server = ThreadingServer((args.host, args.port), lambda *a, **kw: handler(*a, directory=str(ROOT), **kw))
    port = server.server_address[1]
    url = f"http://{args.host}:{port}/z-picedit-host.html"
    print(f"[Z-PicEditor Host] serving {ROOT}", flush=True)
    print(f"[Z-PicEditor Host] URL: {url}", flush=True)
    print(f"[Z-PicEditor Host] source: {source}", flush=True)
    print(f"[Z-PicEditor Host] waiting for editor result...", flush=True)
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    if not args.no_browser:
        threading.Thread(target=lambda: (time.sleep(0.4), open_browser(url, args.browser)), daemon=True).start()

    deadline = time.time() + max(1.0, args.timeout)
    try:
        while not state.done.wait(timeout=0.2):
            if time.time() >= deadline:
                break
    except KeyboardInterrupt:
        state.cancelled = True
        state.done.set()

    server.shutdown()
    server.server_close()

    if state.result_bytes is not None:
        try:
            output.parent.mkdir(parents=True, exist_ok=True)
            tmp = output.with_name(output.name + ".tmp")
            tmp.write_bytes(state.result_bytes)
            os.replace(tmp, output)
        except Exception as exc:
            payload = base_meta(source, output, "error", f"failed to write output: {exc}")
            write_meta(meta, payload)
            print(f"[Z-PicEditor Host] error: {exc}", file=sys.stderr)
            return 1
        w, h = parse_image_bytes_size(state.result_bytes)
        payload = base_meta(source, output, "ok", "")
        payload.update({
            "format": format_from_name(output.name),
            "width": w,
            "height": h,
            "bytes": len(state.result_bytes),
            "fileName": state.result_name,
        })
        write_meta(meta, payload)
        print(f"[Z-PicEditor Host] status=ok output={output} bytes={len(state.result_bytes)} size={w}x{h}", flush=True)
        return 0

    if state.cancelled:
        payload = base_meta(source, output, "cancelled", "cancelled by user")
        write_meta(meta, payload)
        print("[Z-PicEditor Host] status=cancelled", flush=True)
        return 0

    payload = base_meta(source, output, "error", f"timed out waiting for editor result after {args.timeout}s")
    write_meta(meta, payload)
    print(f"[Z-PicEditor Host] status=error {payload['message']}", flush=True)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())