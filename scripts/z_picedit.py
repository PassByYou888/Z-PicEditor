#!/usr/bin/env python3
"""Z-PicEditor local launcher: serve the web editor and optionally open it in a browser."""
from __future__ import annotations

import argparse
import functools
import http.server
import os
import socket
import socketserver
import shutil
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Handler(http.server.SimpleHTTPRequestHandler):
    open_file_path: Path | None = None

    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".js": "application/javascript",
        ".mjs": "application/javascript",
        ".css": "text/css",
        ".wasm": "application/wasm",
        ".onnx": "application/octet-stream",
    }

    def do_GET(self):
        if self.path.split("?", 1)[0] == "/__zopen__/current" and self.open_file_path is not None:
            import mimetypes
            data = self.open_file_path.read_bytes()
            ctype = mimetypes.guess_type(str(self.open_file_path))[0] or "application/octet-stream"
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)
            return
        super().do_GET()

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, fmt, *args):
        if os.environ.get("Z_PICEDIT_VERBOSE") == "1":
            super().log_message(fmt, *args)


def pick_port(host: str, preferred: int) -> int:
    for port in (preferred, 0):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind((host, port))
                return s.getsockname()[1]
            except OSError:
                continue
    raise RuntimeError("No free local port available")


def is_chromium_family(executable: str) -> bool:
    name = Path(executable).name.lower()
    return any(token in name for token in (
        "chromium", "chrome", "google-chrome", "msedge", "microsoft-edge",
    ))


def find_system_chromium() -> str | None:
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


def open_editor_window(url: str, browser: str | None, app_mode: bool) -> None:
    """Open the standalone editor, preferring a dedicated Chromium app window."""
    target = browser or find_system_chromium()
    if target:
        try:
            if app_mode and is_chromium_family(target):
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
                subprocess.Popen([target, url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return
        except OSError:
            pass
    try:
        webbrowser.open(url, new=2)
    except Exception:
        pass


def main() -> int:
    parser = argparse.ArgumentParser(description="Start Z-PicEditor standalone tool or local web editor")
    parser.add_argument("image", nargs="?", help="optional image to open on startup")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--open", dest="open_file", metavar="IMAGE", help="image to open on startup")
    parser.add_argument("--no-browser", action="store_true", help="do not open an editor window")
    parser.add_argument("--app", action=argparse.BooleanOptionalAction, default=True,
                        help="prefer a dedicated Chromium app window (default: enabled; use --no-app for a normal browser tab)")
    parser.add_argument("--browser", default=os.environ.get("BROWSER"), help="browser executable to use")
    parser.add_argument("--print-url", action="store_true", help="print URL and exit after server starts")
    args = parser.parse_args()
    open_file = args.open_file or args.image

    port = pick_port(args.host, args.port)
    handler = functools.partial(Handler, directory=str(ROOT))
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    with socketserver.ThreadingTCPServer((args.host, port), handler) as httpd:
        url = f"http://{args.host}:{port}/index.html"
        query = []
        if open_file:
            p = Path(open_file).expanduser().resolve()
            if p.exists():
                Handler.open_file_path = p
                query.append("open=1")
            else:
                print(f"[Z-PicEditor] warning: file not found: {p}", file=sys.stderr)
        if query:
            url += "?" + "&".join(query)
        print(f"[Z-PicEditor] serving {ROOT}", flush=True)
        print(f"[Z-PicEditor] URL: {url}", flush=True)
        print("[Z-PicEditor] press Ctrl+C to stop", flush=True)
        if args.print_url:
            return 0
        if not args.no_browser:
            threading.Thread(
                target=lambda: (time.sleep(0.4), open_editor_window(url, args.browser, args.app)),
                daemon=True,
            ).start()
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n[Z-PicEditor] stopped", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
