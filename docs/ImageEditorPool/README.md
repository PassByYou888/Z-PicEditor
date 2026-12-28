# ImageEditorPool — Pascal 图片编辑器选项池

把宿主内置图片编辑器从单一编辑器扩展为可插拔的**多编辑器选项池**。每个编辑器都是可交互的专业 GUI（原生窗口或 Chromium 独立编辑窗口）：用户在界面内真实编辑，点击「完成并返回」把图片交回 Pascal/Lazarus 宿主，或点击「取消并返回」保留原图。

## 当前可选项（3 个，全部已就绪）

| 选项 ID | 界面名称 | 类型 | 状态 |
| --- | --- | --- | --- |
| `z-picedit` | Z-PicEditor（日常图片编辑·Web 引擎） | iekWeb | 默认选项；Host Bridge + miniPaint 5.0.1（MIT） |
| `paintfe-lf` | PaintFE-LF（轻量） | iekNative | 已内置改版 GUI，支持宿主返回 |
| `lazpaint` | LazPaint（原生矢量/位图） | iekNative | 已内置改版 GUI，支持宿主返回 |

- 默认优先级：`z-picedit` → `paintfe-lf` → `lazpaint`，用户可在宿主下拉框自由切换。
- 三者统一入口均为：`<editor> <source-image> --return-output <out> --return-meta <out.meta.json>`。
- 三者都提供「完成并返回 / 取消并返回」交互入口（Z-PicEditor 固定顶栏；PaintFE-LF、LazPaint 顶部工具栏并排按钮），返回后编辑器窗口关闭、宿主刷新预览。
- 环境变量可覆盖可执行路径：`Z_PICEDIT_HOST`、`PAINTFE_LF_BIN`、`LAZPAINT_BIN`。

## 已完成能力

- 候选编辑器选型展示（8 个候选与真实界面截图）：已完成。
- Z-PicEditor 默认选项 + Host Bridge + Pascal 单元：已完成并实机验证。
- PaintFE-LF 改版 GUI 宿主返回：已完成并实机验证。
- LazPaint 改版 GUI 宿主返回：已完成并实机验证。
- Pascal 宿主适配单元 `src/ImageEditorPool.pas`：已完成。
- Lazarus LCL 宿主 Demo（`.lfm/.pas` 成对）：已完成并实机跑通。
- 三选项宿主下拉切换 + 返回刷新端到端：已完成并实机跑通。
- 全部编辑器交互式 GUI 改造（真实绘制 + 完成/取消按钮 + 像素校验）：已完成并实机跑通。
- PaintFE-LF 无界面图片编辑 + Pascal 封装：已完成并实机验证（`editors/paintfe-lf-headless/`、`src/PaintFE.Headless.pas`、`demo_headless/`）。

## 目录结构

```
ImageEditorPool/
├── src/ImageEditorPool.pas          # 多编辑器选项池：登记、拉起、解析返回 meta
├── src/PaintFE.Headless.pas         # PaintFE-LF 无界面图片编辑 Pascal 封装
├── demo_headless/                   # 无界面编辑控制台 Demo
├── demo/
│   ├── HostEditorDemo.lpr / .lpi
│   ├── EditorDemoFormUnit.pas / .lfm  # Lazarus LCL 宿主（正文 13–18pt）
│   └── bin/HostEditorDemo
├── editors/lazpaint/                # LazPaint 构建与返回协议自测
├── editors/paintfe-lf-headless/     # 无界面 CLI 包装器与说明
├── third_party/paintfe-lf/          # 改版 PaintFE-LF GUI 可执行文件
├── third_party/lazpaint/            # 改版 LazPaint 源码与可执行文件
├── patches/                         # PaintFE-LF、LazPaint 与 bgracontrols 补丁
├── tests/assets/sample.png          # 测试图
├── tests/test_pool_editors_e2e.py   # PaintFE-LF / LazPaint 真实绘制 + 完成/取消 GUI 端到端测试
└── docs/screenshots/                # 单窗口实跑截图
```

## 统一返回协议

宿主拉起编辑器：

```
<editor> <source-image> --return-output <out.png> --return-meta <out.png.meta.json>
```

meta JSON 示例：

```json
{
  "version": "1.0",
  "status": "ok",
  "output": "/tmp/out.png",
  "source": "/path/source.png",
  "format": "png",
  "width": 960,
  "height": 640,
  "bytes": 27796,
  "message": "",
  "unix_ms": 1798466393775
}
```

- `status = "ok"`：导出图片已就绪，宿主刷新预览。
- `status = "cancelled"`：用户直接关闭编辑器，宿主保留原图。
- `status = "error"`：返回 `message` 说明原因。

## 构建与运行

```bash
# 1) 构建宿主 Demo
cd demo
export PATH=/home/user/lazbin:/home/user/fpcinst/bin:$PATH
/home/user/lazarus_linux_root/usr/share/lazarus/4.2.0/lazbuild \
  --lazarusdir=/home/user/lazarus_linux_root/usr/share/lazarus/4.2.0 \
  --compiler=/home/user/fpcinst/bin/fpc HostEditorDemo.lpi

# 2) 运行 Host Demo（可传一张初始图片）
DISPLAY=:99 ./bin/HostEditorDemo ../tests/assets/sample.png
```

Demo 点击路径：
1. 在「编辑器」下拉框选择 `Z-PicEditor`、`PaintFE-LF` 或 `LazPaint`（默认 `Z-PicEditor`）。
2. 点击「编辑图片」，等待所选编辑器窗口打开。
3. 在编辑器窗口内直接编辑图像（画笔/调整大小/翻转等），点击编辑器自己的「完成并返回」或「取消并返回」（PaintFE-LF / LazPaint 也支持 `Ctrl+Enter` 完成返回）。
4. 完成后编辑器窗口关闭，宿主自动刷新缩略图并在日志区显示协议回传字段；取消则保留原图不变。

## 实机验证结果

- 初始宿主界面日志：`z-picedit（已就绪）`、`paintfe-lf（已就绪）`、`lazpaint（已就绪）` 三条同时出现。
- Z-PicEditor：宿主独立 Chromium 编辑窗口 → 调整大小 480 → 水平翻转 → 顶栏「完成并返回」→ `status=ok`、480×320、94,298 字节，窗口自动关闭，宿主刷新预览；顶栏「取消并返回」→ `status=cancelled`、无输出图片。
- PaintFE-LF：下拉切换 `paintfe-lf` → 打开原生 GUI → `B` 选画笔并真实绘制笔迹 → 点击「完成并返回」→ `status=ok`、960×640、39,317 字节，导出图与源图差异 2,378 像素；点击「取消并返回」→ `status=cancelled`、无输出图片。
- LazPaint：下拉切换 `lazpaint` → 打开原生 GUI → `B` 选画笔并真实绘制笔迹 → 点击「完成并返回」→ `status=ok`、960×640、34,588 字节，导出图与源图差异 2,062 像素；点击「取消并返回」→ `status=cancelled`、无输出图片。
- 截图：`docs/screenshots/01_host_demo_initial.png`、`02_lazpaint_host_editor.png`、`03_host_demo_after_return.png`、`04_paintfe_host_editor.png`、`05_host_demo_after_return_paintfe.png`。

## 回归测试

```bash
# 三个选项的宿主端到端（Z-PicEditor 使用 Z-PicEditor 仓库内 Host Bridge E2E）
python3 tests/test_pool_editors_e2e.py
```

测试会真实启动宿主 Demo，下拉切换 `paintfe-lf`、`lazpaint`，打开原生 GUI 后真实绘制画笔笔迹，并分别点击编辑器自己的「完成并返回」「取消并返回」，校验导出图像素确有变化（完成）或不产生输出文件（取消）与 meta 状态；全部通过才返回 0。

Z-PicEditor（Host Bridge + 独立 Chromium 窗口）由以下测试覆盖：

```bash
cd ../Z-PicEditor
DISPLAY=:99 python3 tests/test_pascal_host_e2e.py
DISPLAY=:99 python3 tests/test_pascal_host_cancel_e2e.py
```