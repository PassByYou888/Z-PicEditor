# LazPaint 宿主返回改造（Linux / Lazarus）

本目录记录把开源图片编辑器 **LazPaint** 改造成宿主内置图片编辑器的补丁与验证方式。

## 上游基线

- 仓库：`https://github.com/bgrabitmap/lazpaint.git`
- 提交：`403763550f910cd60d13825820808a5731434e0f`
- 子模块：`use/bgrabitmap`、`use/bgracontrols`
- 许可：GPL-3.0-or-later

## 改造内容

1. **宿主协议参数**：支持 `--return-output <file>`、`--return-meta <file>`、`--return-format <fmt>`、`--return-quality <n>`，并在启动时剥离这些参数，避免被当作待打开文件。
2. **统一返回 UI**：宿主模式下在编辑器顶部工具栏并排显示「取消并返回」「完成并返回」按钮；支持 `Ctrl+Enter` 快捷键完成返回。
3. **统一返回协议**：点击「完成并返回」或 `Ctrl+Enter` 后导出当前平铺图像到指定路径，并写入 JSON meta：
   - 成功：`status = "ok"`，含 `output/source/format/width/height/bytes/unix_ms`。
   - 取消：点击「取消并返回」或直接关闭窗口（如 `Alt+F4`）时写入 `status = "cancelled"`，不生成输出图片。
4. **FPC 3.2.2 语法兼容**：修正上游使用的复合赋值写法（`+=/-=/*=//=`），使 Lazarus 4.2.0 + FPC 3.2.2 可编译。
5. **宿主启动时序**：先解析 `--return-*` 参数并启用宿主模式，再创建主窗体，保证按钮与协议状态正确初始化。

补丁文件：
- `patches/lazpaint-host-return.patch`
- `patches/bgracontrols-fpc322-compat.patch`

## 编译

```bash
bash editors/lazpaint/build_linux.sh
```

产物：
`third_party/lazpaint/lazpaint/release/bin/lazpaint`

## 协议自测

需在已有 X 显示（默认 `DISPLAY=:99`）中运行：

```bash
bash editors/lazpaint/test_host_return.sh
```

输出：
- `[PASS] cancel path: status=cancelled, no output`
- `[PASS] return path: status=ok, output exported`

## 手工调用

```bash
DISPLAY=:99 ./third_party/lazpaint/lazpaint/release/bin/lazpaint \
  tests/assets/sample.png \
  --return-output /tmp/out.png \
  --return-meta /tmp/out.png.meta.json
```

## 实测结论

- 窗口内「取消并返回」「完成并返回」按钮真实可见，可点击返回。
- 真实画笔绘制后点击「完成并返回」，导出图像与源图差异 2,062 像素，meta 完整。
- 点击「取消并返回」或 `Alt+F4` 直接关闭时写入 `status=cancelled` 且不生成输出图。
- 已接入 Pascal 多编辑器池宿主 Demo，完成“打开图片 → 编辑 → 点击完成并返回 → 宿主刷新预览”闭环。

截图见 `docs/screenshots/`。