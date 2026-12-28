#!/usr/bin/env python3
"""Real JSON-RPC smoke test for Z-PicEditor MCP server (no mocks)."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "tests/assets/sample.png"


def main() -> int:
    proc = subprocess.Popen(
        [sys.executable, str(ROOT / "mcp/z_picedit_mcp.py")],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
    )
    assert proc.stdin and proc.stdout

    def rpc(obj: dict) -> dict:
        proc.stdin.write(json.dumps(obj) + "\n")
        proc.stdin.flush()
        line = proc.stdout.readline()
        assert line, "MCP server closed stdout"
        return json.loads(line)

    init = rpc({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
        "protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}}})
    assert init["result"]["serverInfo"]["name"] == "Z-PicEditor"

    ping = rpc({"jsonrpc": "2.0", "id": 2, "method": "ping"})
    assert ping["result"] == {}

    tools = rpc({"jsonrpc": "2.0", "id": 3, "method": "tools/list"})["result"]["tools"]
    names = [t["name"] for t in tools]
    for expected in ("z_picedit_info", "z_picedit_edit_image", "z_picedit_batch_edit", "z_picedit_presets"):
        assert expected in names, expected

    with tempfile.TemporaryDirectory(prefix="zpe_mcp_") as td:
        out = Path(td) / "edited.jpg"
        call = rpc({"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {
            "name": "z_picedit_edit_image", "arguments": {
                "input_path": str(SAMPLE), "output_path": str(out),
                "crop_x": 10, "crop_y": 10, "crop_width": 600, "crop_height": 400,
                "width": 300, "keep_aspect": True, "rotate_degrees": 90,
                "flip_horizontal": True, "brightness": 10, "contrast": 5,
                "format": "JPG", "quality": 90,
            }
        }})
        assert call["result"]["isError"] is False, call
        payload = json.loads(call["result"]["content"][0]["text"])
        assert payload["ok"] is True
        with Image.open(out) as im:
            assert im.size == (200, 300), im.size
            assert im.format == "JPEG"

        batch = rpc({"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {
            "name": "z_picedit_batch_edit", "arguments": {"items": [
                {"input_path": str(SAMPLE), "output_path": str(Path(td) / "a.png"), "width": 128},
                {"input_path": str(SAMPLE), "output_path": str(Path(td) / "b.webp"), "width": 256, "format": "WEBP"},
            ]}
        }})
        bpayload = json.loads(batch["result"]["content"][0]["text"])
        assert bpayload["ok"] and bpayload["total"] == 2 and bpayload["failed"] == 0, bpayload

        info = rpc({"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params": {
            "name": "z_picedit_info", "arguments": {"path": str(out)}}})
        info_payload = json.loads(info["result"]["content"][0]["text"])
        assert info_payload["width"] == 200 and info_payload["height"] == 300

        missing = rpc({"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": {
            "name": "z_picedit_info", "arguments": {"path": str(Path(td) / "missing.png")}}})
        assert missing["result"]["isError"] is True

    proc.stdin.close()
    proc.wait(timeout=5)
    print("MCP E2E PASS: initialize/ping/tools/list/edit/batch/info/error")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
