#!/usr/bin/env python3
"""Z-PicEditor MCP server (stdio JSON-RPC 2.0).

Provides headless daily image operations (info / edit / batch edit / presets) that pair with
the Z-PicEditor web UI. Every tool returns JSON text content and real output files.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

from PIL import Image, ImageEnhance, ImageOps

VERSION = "0.1.0"
SERVER_NAME = "Z-PicEditor"

IMAGE_FORMATS = {"PNG", "JPG", "JPEG", "WEBP"}
PRESETS = [
    {"id": "web-1280", "name": "网页长边 1280", "width": 1280, "height": None, "keep_aspect": True, "format": "PNG"},
    {"id": "wechat-1080", "name": "公众号宽度 1080", "width": 1080, "height": None, "keep_aspect": True, "format": "JPG"},
    {"id": "thumb-512", "name": "缩略图 512", "width": 512, "height": 512, "keep_aspect": True, "format": "PNG"},
    {"id": "avatar-256", "name": "头像 256x256", "width": 256, "height": 256, "keep_aspect": False, "format": "PNG"},
]


def _json_text(payload: Any) -> str:
    return json.dumps(payload, ensure_ascii=False, indent=2)


def _error(message: str) -> dict[str, Any]:
    return {"isError": True, "content": [{"type": "text", "text": message}]}


def _ok(payload: Any) -> dict[str, Any]:
    return {"isError": False, "content": [{"type": "text", "text": _json_text(payload)}]}


def _norm_format(fmt: str | None, output_path: Path) -> str:
    if fmt:
        f = str(fmt).strip().upper()
        if f == "JPEG":
            f = "JPG"
        if f not in ("PNG", "JPG", "WEBP"):
            raise ValueError(f"不支持的导出格式: {fmt}（可用 PNG/JPG/WEBP）")
        return f
    ext = output_path.suffix.lower().lstrip(".")
    if ext in ("jpg", "jpeg"):
        return "JPG"
    if ext == "webp":
        return "WEBP"
    return "PNG"


def _flatten_for_jpg(im: Image.Image) -> Image.Image:
    has_alpha = im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info)
    if has_alpha:
        rgba = im.convert("RGBA")
        bg = Image.new("RGB", rgba.size, (255, 255, 255))
        bg.paste(rgba, mask=rgba.split()[-1])
        return bg
    return im.convert("RGB")


def _apply_edit(args: dict[str, Any]) -> dict[str, Any]:
    input_path = Path(str(args.get("input_path", ""))).expanduser()
    output_path = Path(str(args.get("output_path", ""))).expanduser()
    if not input_path.is_file():
        raise FileNotFoundError(f"输入图片不存在: {input_path}")
    if not str(output_path):
        raise ValueError("必须提供 output_path")
    output_path = output_path.resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    operations: list[str] = []

    with Image.open(input_path) as src:
        im = ImageOps.exif_transpose(src).copy()
        operations.append("exif_transpose")

        # 1. crop
        crop_fields = [args.get("crop_x"), args.get("crop_y"), args.get("crop_width"), args.get("crop_height")]
        if any(v is not None for v in crop_fields):
            if any(v is None for v in crop_fields):
                raise ValueError("裁剪需要同时提供 crop_x、crop_y、crop_width、crop_height")
            x, y, w, h = (int(v) for v in crop_fields)
            if x < 0 or y < 0 or w <= 0 or h <= 0:
                raise ValueError("裁剪参数必须满足 x>=0, y>=0, width>0, height>0")
            if x + w > im.width or y + h > im.height:
                raise ValueError(f"裁剪区域超出图片范围（原图 {im.width}x{im.height}）")
            im = im.crop((x, y, x + w, y + h))
            operations.append(f"crop({x},{y},{w},{h})")

        # 2. resize
        rw, rh = args.get("width"), args.get("height")
        if rw is not None or rh is not None:
            keep = args.get("keep_aspect", True)
            if rw is not None and int(rw) <= 0:
                raise ValueError("width 必须大于 0")
            if rh is not None and int(rh) <= 0:
                raise ValueError("height 必须大于 0")
            if keep:
                if rw is not None and rh is not None:
                    # fit inside the box while preserving aspect ratio
                    im.thumbnail((int(rw), int(rh)), Image.Resampling.LANCZOS)
                    operations.append(f"resize_fit({int(rw)}x{int(rh)})")
                elif rw is not None:
                    new_h = max(1, round(im.height * int(rw) / im.width))
                    im = im.resize((int(rw), new_h), Image.Resampling.LANCZOS)
                    operations.append(f"resize_width({int(rw)}x{new_h})")
                else:
                    new_w = max(1, round(im.width * int(rh) / im.height))
                    im = im.resize((new_w, int(rh)), Image.Resampling.LANCZOS)
                    operations.append(f"resize_height({new_w}x{int(rh)})")
            else:
                if rw is None:
                    rw = im.width
                if rh is None:
                    rh = im.height
                im = im.resize((int(rw), int(rh)), Image.Resampling.LANCZOS)
                operations.append(f"resize_exact({int(rw)}x{int(rh)})")

        # 3. rotate (positive = clockwise)
        rot = args.get("rotate_degrees")
        if rot is not None and float(rot) % 360 != 0:
            deg = float(rot) % 360
            im = im.rotate(-deg, expand=True, resample=Image.Resampling.BICUBIC)
            operations.append(f"rotate({deg:g}deg)")
        elif rot is not None:
            operations.append("rotate(0deg)")

        # 4. flips
        if args.get("flip_horizontal"):
            im = ImageOps.mirror(im)
            operations.append("flip_horizontal")
        if args.get("flip_vertical"):
            im = ImageOps.flip(im)
            operations.append("flip_vertical")

        # 5. color / tone adjustments, values are percent deltas (-100..100)
        for key, enhancer in (("brightness", "Brightness"), ("contrast", "Contrast"),
                              ("saturation", "Color"), ("sharpness", "Sharpness")):
            delta = args.get(key)
            if delta is None:
                continue
            factor = max(0.0, 1.0 + float(delta) / 100.0)
            if abs(factor - 1.0) > 1e-9:
                im = getattr(ImageEnhance, enhancer)(im).enhance(factor)
                operations.append(f"{key}({float(delta):+g}%)")

        fmt = _norm_format(args.get("format"), output_path)
        quality = int(args.get("quality", 92))
        if quality < 1 or quality > 100:
            raise ValueError("quality 必须在 1..100 之间")

        if fmt == "JPG":
            out = _flatten_for_jpg(im)
            out.save(output_path, format="JPEG", quality=quality, optimize=True)
        elif fmt == "WEBP":
            out = im
            out.save(output_path, format="WEBP", quality=quality, method=4)
        else:
            out = im
            out.save(output_path, format="PNG", optimize=True)

        return {
            "ok": True,
            "input_path": str(input_path.resolve()),
            "output_path": str(output_path),
            "format": fmt,
            "quality": quality if fmt != "PNG" else None,
            "width": out.width,
            "height": out.height,
            "mode": out.mode,
            "size_bytes": output_path.stat().st_size,
            "operations": operations,
        }


def _apply_info(args: dict[str, Any]) -> dict[str, Any]:
    p = Path(str(args.get("path", ""))).expanduser().resolve()
    if not p.is_file():
        raise FileNotFoundError(f"图片不存在: {p}")
    with Image.open(p) as im:
        return {
            "ok": True,
            "path": str(p),
            "width": im.width,
            "height": im.height,
            "format": im.format,
            "mode": im.mode,
            "size_bytes": p.stat().st_size,
        }


def _apply_batch(args: dict[str, Any]) -> dict[str, Any]:
    items = args.get("items")
    if not isinstance(items, list) or not items:
        raise ValueError("items 必须是非空数组")
    results = []
    errors = 0
    for i, item in enumerate(items):
        if not isinstance(item, dict):
            errors += 1
            results.append({"index": i, "ok": False, "error": "item 必须是对象"})
            continue
        try:
            results.append({"index": i, **_apply_edit(item)})
        except Exception as exc:  # keep processing the rest
            errors += 1
            results.append({"index": i, "ok": False, "error": str(exc)})
    return {"ok": errors == 0, "total": len(items), "failed": errors, "results": results}


TOOLS = [
    {
        "name": "z_picedit_info",
        "description": "读取图片的尺寸、格式、色彩模式与文件大小。",
        "inputSchema": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "图片绝对路径或相对路径"}},
            "required": ["path"],
        },
    },
    {
        "name": "z_picedit_edit_image",
        "description": "用 Z-PicEditor 无界面引擎对单张图片做日常编辑：裁剪、调整大小、旋转、翻转、亮度/对比度/饱和度/锐度调整，并按 PNG/JPG/WEBP 导出。处理顺序：EXIF 校正 → 裁剪 → 调整大小 → 旋转（正数为顺时针）→ 翻转 → 色彩调整 → 保存。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "input_path": {"type": "string", "description": "输入图片路径"},
                "output_path": {"type": "string", "description": "输出文件路径（必须提供，不能覆盖输入时可换路径）"},
                "crop_x": {"type": "number", "description": "裁剪起点 X"},
                "crop_y": {"type": "number", "description": "裁剪起点 Y"},
                "crop_width": {"type": "number", "description": "裁剪宽度"},
                "crop_height": {"type": "number", "description": "裁剪高度"},
                "width": {"type": "number", "description": "目标宽度（像素）"},
                "height": {"type": "number", "description": "目标高度（像素）"},
                "keep_aspect": {"type": "boolean", "default": True, "description": "保持比例；true 且同时给宽高时按框内等比缩放，false 为精确拉伸"},
                "rotate_degrees": {"type": "number", "description": "顺时针旋转角度，常用 90/180/270"},
                "flip_horizontal": {"type": "boolean", "description": "是否水平翻转"},
                "flip_vertical": {"type": "boolean", "description": "是否垂直翻转"},
                "brightness": {"type": "number", "description": "亮度增减百分比，0 不变，例如 15 表示提亮 15%，-20 表示压暗 20%"},
                "contrast": {"type": "number", "description": "对比度增减百分比，0 不变"},
                "saturation": {"type": "number", "description": "饱和度增减百分比，0 不变"},
                "sharpness": {"type": "number", "description": "锐度增减百分比，0 不变"},
                "format": {"type": "string", "enum": ["PNG", "JPG", "WEBP"], "description": "导出格式，未提供时按输出扩展名推断，默认 PNG"},
                "quality": {"type": "number", "default": 92, "description": "JPG/WEBP 质量 1-100"},
            },
            "required": ["input_path", "output_path"],
        },
    },
    {
        "name": "z_picedit_batch_edit",
        "description": "批量执行与 z_picedit_edit_image 相同的日常图片编辑，返回每张图片的成功/失败结果。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "items": {
                    "type": "array",
                    "description": "编辑任务数组，每个元素包含 input_path、output_path 及可选编辑参数",
                    "items": {
                        "type": "object",
                        "properties": {
                            "input_path": {"type": "string"},
                            "output_path": {"type": "string"},
                            "crop_x": {"type": "number"},
                            "crop_y": {"type": "number"},
                            "crop_width": {"type": "number"},
                            "crop_height": {"type": "number"},
                            "width": {"type": "number"},
                            "height": {"type": "number"},
                            "keep_aspect": {"type": "boolean"},
                            "rotate_degrees": {"type": "number"},
                            "flip_horizontal": {"type": "boolean"},
                            "flip_vertical": {"type": "boolean"},
                            "brightness": {"type": "number"},
                            "contrast": {"type": "number"},
                            "saturation": {"type": "number"},
                            "sharpness": {"type": "number"},
                            "format": {"type": "string", "enum": ["PNG", "JPG", "WEBP"]},
                            "quality": {"type": "number"},
                        },
                        "required": ["input_path", "output_path"],
                    },
                }
            },
            "required": ["items"],
        },
    },
    {
        "name": "z_picedit_presets",
        "description": "列出 Z-PicEditor 常用的导出尺寸预设。",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


def call_tool(name: str, args: dict[str, Any]) -> dict[str, Any]:
    try:
        if name == "z_picedit_info":
            return _ok(_apply_info(args))
        if name == "z_picedit_edit_image":
            return _ok(_apply_edit(args))
        if name == "z_picedit_batch_edit":
            return _ok(_apply_batch(args))
        if name == "z_picedit_presets":
            return _ok({"ok": True, "presets": PRESETS})
        return _error(f"未知工具: {name}")
    except Exception as exc:
        return _error(str(exc))


def handle_request(req: dict[str, Any]) -> dict[str, Any] | None:
    method = req.get("method")
    req_id = req.get("id")
    if method is None:
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32600, "message": "Invalid Request"}}
    if method.startswith("notifications/"):
        return None
    if method == "initialize":
        protocol = (req.get("params") or {}).get("protocolVersion") or "2024-11-05"
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": protocol,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": SERVER_NAME, "version": VERSION},
                "instructions": "Z-PicEditor 是日常图片编辑器。可使用 z_picedit_edit_image / z_picedit_batch_edit 做无界面裁剪、缩放、旋转、翻转和色彩调整；浏览器界面可通过 python scripts/z_picedit.py 启动。",
            },
        }
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        params = req.get("params") or {}
        name = params.get("name")
        arguments = params.get("arguments") or {}
        if not isinstance(name, str) or not isinstance(arguments, dict):
            return {"jsonrpc": "2.0", "id": req_id,
                    "error": {"code": -32602, "message": "Invalid params"}}
        if name not in {t["name"] for t in TOOLS}:
            return {"jsonrpc": "2.0", "id": req_id,
                    "error": {"code": -32602, "message": f"Unknown tool: {name}"}}
        return {"jsonrpc": "2.0", "id": req_id, "result": call_tool(name, arguments)}
    if req_id is None:
        return None
    return {"jsonrpc": "2.0", "id": req_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"}}


def main() -> int:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            resp = {"jsonrpc": "2.0", "id": None,
                    "error": {"code": -32700, "message": "Parse error"}}
        else:
            try:
                resp = handle_request(req)
            except Exception as exc:
                resp = {"jsonrpc": "2.0", "id": req.get("id"),
                        "error": {"code": -32603, "message": str(exc)}}
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
