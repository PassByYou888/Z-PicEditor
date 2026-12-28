#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Z-PicEditor x Z-AgentHub real end-to-end check.

Loads a temporary copy of Z-AgentHub's configuration, registers the Z-PicEditor
MCP server in the copy, connects via Z-AgentHub's own hub_mcp.add_stdio_mcp_tools,
and calls tools through its ToolRegistry. The real z_agenthub.json is never modified.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--agenthub", default=os.environ.get("Z_AGENTHUB_DIR", str(ROOT.parent / "Z-AgentHub")))
    ap.add_argument("--python", default=sys.executable)
    args = ap.parse_args()

    agenthub = Path(args.agenthub).resolve()
    src_cfg = agenthub / "z_agenthub.json"
    for p in (src_cfg, agenthub / "src" / "hub_mcp.py", agenthub / "src" / "hub_config.py"):
        if not p.exists():
            print(f"FAIL missing prerequisite: {p}")
            return 2

    sys.path.insert(0, str(agenthub / "src"))
    from hub_config import HubConfig  # type: ignore
    from agent_tools import ToolRegistry  # type: ignore
    from hub_mcp import add_stdio_mcp_tools  # type: ignore

    checks: list[tuple[str, bool, str]] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        checks.append((name, ok, detail))
        print(("PASS " if ok else "FAIL ") + name + ((" :: " + detail) if detail else ""))

    src_hash = sha256(src_cfg)
    tmp = Path(tempfile.mkdtemp(prefix="zpe_agenthub_"))
    try:
        cfg = tmp / "z_agenthub.json"
        shutil.copyfile(src_cfg, cfg)
        raw = json.loads(cfg.read_text(encoding="utf-8"))
        sources = raw.setdefault("sources", {})
        servers = sources.setdefault("mcp_servers", [])
        entry = {
            "id": "z-picedit",
            "enabled": True,
            "transport": "stdio",
            "command": args.python,
            "args": ["-X", "utf8", str(ROOT / "mcp" / "z_picedit_mcp.py")],
            "cwd": str(ROOT),
            "env": {"PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"},
            "risk": "write",
            "timeout_s": 60,
        }
        servers.append(entry)
        cfg.write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")

        hub_cfg = HubConfig.load(cfg)
        loaded = list(getattr(hub_cfg, "mcp_servers", []))
        loaded_entry = next((s for s in loaded if s.get("id") == "z-picedit"), None)
        check("Z-AgentHub HubConfig recognizes z-picedit", loaded_entry is not None,
              f"servers={len(loaded)}")

        reg = ToolRegistry()
        info = add_stdio_mcp_tools(reg, loaded_entry or {}) if loaded_entry else {"ok": False, "error": "no entry"}
        names = list(info.get("registered", []))
        expected = {
            "mcp__z-picedit__z_picedit_info",
            "mcp__z-picedit__z_picedit_edit_image",
            "mcp__z-picedit__z_picedit_batch_edit",
            "mcp__z-picedit__z_picedit_presets",
        }
        check("Z-AgentHub connects z-picedit MCP and lists tools",
              bool(info.get("ok")) and expected.issubset(set(names)),
              f"ok={info.get('ok')} registered={len(names)} error={info.get('error','')}")

        if expected.issubset(set(names)):
            sample = ROOT / "tests" / "assets" / "sample.png"
            out = tmp / "agenthub_edit.jpg"
            res = reg.call("mcp__z-picedit__z_picedit_edit_image", {
                "input_path": str(sample), "output_path": str(out),
                "width": 240, "keep_aspect": True, "rotate_degrees": 90,
                "flip_horizontal": True, "brightness": 8, "format": "JPG", "quality": 88,
            })
            text = json.dumps(res, ensure_ascii=False)
            ok_edit = out.exists()
            if ok_edit:
                with Image.open(out) as im:
                    ok_edit = im.size == (160, 240) and im.format == "JPEG"
            check("Z-AgentHub calls z_picedit_edit_image", ok_edit, text[:180])

            res2 = reg.call("mcp__z-picedit__z_picedit_info", {"path": str(out)})
            text2 = json.dumps(res2, ensure_ascii=False)
            info_ok = False
            try:
                rtext = res2.get("result", "") if isinstance(res2, dict) else ""
                info_obj = json.loads(rtext) if isinstance(rtext, str) else rtext
                info_ok = info_obj.get("width") == 160 and info_obj.get("height") == 240
            except Exception:
                info_ok = False
            check("Z-AgentHub calls z_picedit_info", info_ok, text2[:180])

            res3 = reg.call("mcp__z-picedit__z_picedit_presets", {})
            text3 = json.dumps(res3, ensure_ascii=False)
            check("Z-AgentHub calls z_picedit_presets", "avatar-256" in text3, text3[:160])

        client = info.get("client")
        if client is not None:
            try:
                client.close()
            except Exception:
                pass
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    check("original Z-AgentHub config untouched", sha256(src_cfg) == src_hash)
    failed = [c for c in checks if not c[1]]
    print(f"SUMMARY: {len(checks) - len(failed)}/{len(checks)} PASS")
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())