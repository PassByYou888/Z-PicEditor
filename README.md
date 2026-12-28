# Z-PicEditor

Z-PicEditor 是基于 [miniPaint 5.0.1](https://github.com/viliusle/miniPaint)（MIT）改造的**日常图片编辑器**，是一个**双形态独立工具项目**：既能作为独立图片编辑器直接打开、编辑、保存，也能作为可被 API/宿主调用的编辑器集成到其他 APP 中。它不是 Photoshop 替代品，而是把日常最高频的“打开图片 → 调整大小 → 旋转/翻转 → 基础调色 → 保存”集中到清晰、友好的界面中。

## 两种使用形态

- **独立工具**：直接运行 `./z-piceditor`（Windows 双击 `z-piceditor.cmd`），或在命令行传图片路径打开；在编辑器内改图后点「完成并保存」（或 `Ctrl+S`）保存 PNG/JPG/WEBP，不需要宿主或集成代码。
- **API/宿主调用的编辑器**：宿主 APP 通过 Host Bridge（标准 `--return-output/--return-meta` 协议）、iframe/WebView、页面 API 或 MCP 调起编辑器；用户编辑后点「完成并返回」交回宿主，取消则保留原图。
- 两种形态共用同一套编辑器内核与界面；Z-PicEditor 在 zpascal.net 的「工具与应用」分类下独立展示。

## 核心能力

- 顶部 **Z-PicEditor 快捷栏**：打开图片、调整大小、左转/右转、水平/垂直翻转、色阶、自然饱和度。
- **完成并保存 / 完成并返回**：独立模式一键保存 PNG / JPG / WEBP（`Ctrl+S`）；嵌入宿主（`?zhost=1`）时按钮变为「完成并返回」，通过 `postMessage` 回传 Blob。
- 保留 miniPaint 的完整编辑能力：图层、选区、画笔、裁剪、滤镜、历史记录等。
- **解析式交互宿主流程**：宿主点击按钮后弹出独立编辑器窗口（Chromium app 模式、无地址栏），用户直接在专业界面内编辑；窗口顶栏固定提供「完成并返回」「取消并返回」，完成后写回图片并自动关闭窗口，取消则不产出文件。
- **Pascal/Lazarus 宿主桥接**：`host/z-picedit-host` + `pascal/ZPicEditorHost.pas`，按统一 `--return-output/--return-meta` 协议完成并返回，不依赖 WebKit。
- 配套 **MCP stdio 服务**（Pillow 后端）：无界面裁剪、缩放、旋转、翻转、亮度/对比度/饱和度/锐度调整与批量编辑。
- **本地运行**：Python 标准库静态服务器，图片不上传云端。

## 快速开始（独立工具形态）

```bash
cd Z-PicEditor
./z-piceditor tests/assets/sample.png
# 或者
python3 scripts/z_picedit.py --open tests/assets/sample.png
```

不带参数则打开空白编辑器（Linux/macOS 使用 `./z-piceditor`，Windows 使用 `z-piceditor.cmd`）：

```bash
./z-piceditor
```

启动器默认寻找系统 Chromium/Chrome/Edge 并以独立 app 窗口（1440×900、无地址栏）打开编辑器；找不到时回退默认浏览器标签页。需要强制普通浏览器标签页时加 `--no-app`。

MCP 依赖 Pillow（测试环境已安装 10.4.0）：

```bash
pip install pillow
python3 mcp/z_picedit_mcp.py
```

## 截图

- 初始界面：![初始界面](docs/screenshots/01_z_picedit_initial.png)
- 调整大小对话框：![调整大小](docs/screenshots/02_z_picedit_resize_dialog.png)
- 编辑后（缩放 480 + 水平翻转）：![编辑后](docs/screenshots/03_z_picedit_after_edit.png)

宿主桥接与 Pascal 集成：

- 宿主包装页内嵌编辑：![宿主编辑](docs/screenshots/04_z_picedit_host_editor.png)
- 完成并返回提示：![返回提示](docs/screenshots/05_z_picedit_host_returned.png)
- Lazarus 宿主初始界面：![Pascal宿主](docs/screenshots/06_pascal_host_demo_initial.png)
- 宿主刷新编辑结果：![宿主刷新](docs/screenshots/07_pascal_host_demo_after_return.png)

独立编辑窗口与取消返回：

- 独立 Chromium 编辑窗口（顶栏完成/取消）：![独立编辑窗口](docs/screenshots/09_z_picedit_host_window.png)
- 宿主收到取消（保留原图）：![取消返回](docs/screenshots/08_pascal_host_demo_cancelled.png)

截图仅截取 Z-PicEditor 单窗口/单页面视口或 Lazarus 宿主单窗口，无系统任务栏、无鼠标指针、无豆包或账号信息。

## 宿主集成（Linux / Pascal / WebView / iframe）

### 方式 A：Host Bridge（推荐，Pascal/Lazarus 与 Linux 宿主）

```bash
host/z-picedit-host <source.png> --return-output /tmp/out.png --return-meta /tmp/out.png.meta.json
```

宿主拉起的独立编辑窗口中：点击顶栏「完成并返回」（或编辑器内快捷栏同名按钮）后写出图片与 meta（`status=ok`）并自动关闭窗口；点击「取消并返回」写入 `status=cancelled` 且不产生输出文件。

Pascal 宿主可直接使用 `pascal/ZPicEditorHost.pas`：

```pascal
uses ZPicEditorHost;
R := EditImageWithZPicEditor('input.png', '/tmp/out.png');
if R.Success then LoadImageForPreview(R.OutputFile);
```

也可直接接入 `ImageEditorPool` 多编辑器选项池（已登记 `z-picedit`，默认优先）。详见 `docs/host-integration.md`。

### 方式 B：iframe / WebView 嵌入

1. 宿主内嵌 `index.html?zhost=1`，或直接调用页面 API：

```js
// 打开图片（URL / Blob / File / HTMLImageElement）
await window.miniPaint.open(blob, { name: 'photo.png' });

// 调用快捷操作
window.ZPicEditor.action('resize');
window.ZPicEditor.action('rotate_right');

// 导出并取回 Blob
const blob = await window.ZPicEditor.exportBlob('PNG', 92);
```

2. 嵌入模式下点击“完成并返回”，宿主监听：

```js
window.addEventListener('message', (e) => {
  if (e.data && e.data.type === 'z-picedit:result') {
    // e.data: { type, fileName, mime, blob }
    const url = URL.createObjectURL(e.data.blob);
    // 刷新宿主预览或保存到项目
  }
});
```

`window.ZPicEditor` 还提供 `exportDataURL(type, quality)`、`finish()`、`toast(msg)`。

## MCP 服务

`mcp/z_picedit_mcp.py` 是标准 MCP stdio 服务，支持 `initialize`、`ping`、`tools/list`、`tools/call`。

| 工具 | 作用 |
| --- | --- |
| `z_picedit_info` | 读取图片尺寸、格式、模式、文件大小 |
| `z_picedit_edit_image` | 单图编辑：裁剪、缩放、旋转、翻转、亮度/对比度/饱和度/锐度调整，导出 PNG/JPG/WEBP |
| `z_picedit_batch_edit` | 批量编辑，逐项返回成功/失败结果 |
| `z_picedit_presets` | 常用导出尺寸预设 |

示例 MCP 配置：

```json
{
  "mcpServers": {
    "z-picedit": {
      "command": "python3",
      "args": ["/path/to/Z-PicEditor/mcp/z_picedit_mcp.py"]
    }
  }
}
```

编辑顺序固定为：EXIF 校正 → 裁剪 → 调整大小 → 旋转（正数顺时针）→ 翻转 → 色彩调整 → 保存。

## 构建与测试

页面运行文件已构建在 `dist/`。仅在修改 `src/` 后需要重建：

```bash
npm ci
npm run build
```

自动化验证：

```bash
python3 tests/test_mcp.py
python3 tests/test_web_e2e.py        # 需要 Playwright + Chromium
python3 tests/test_host_bridge.py    # Host Bridge 完成/取消协议
DISPLAY=:99.0 python3 tests/test_pascal_host_e2e.py         # Pascal 宿主完成返回端到端
DISPLAY=:99.0 python3 tests/test_pascal_host_cancel_e2e.py  # Pascal 宿主取消返回端到端
python3 ../ImageEditorPool/tests/test_pool_editors_e2e.py   # 三编辑器池交互式 GUI 端到端
```

## 目录结构

```text
Z-PicEditor/
├── index.html                # 入口页面（Z-PicEditor 品牌化）
├── z-picedit.css / .js       # 顶部快捷栏、宿主桥接、导出逻辑
├── dist/                     # 已构建前端 bundle
├── src/                      # miniPaint 源码（main.js 暴露 ZApp/ZGUI）
├── z-picedit-host.html       # 宿主包装页（iframe + 完成/取消回传）
├── host/z-picedit-host       # Host Bridge 启动脚本（统一返回协议）
├── pascal/ZPicEditorHost.pas # Pascal/Lazarus 宿主桥接单元
├── scripts/z_picedit.py      # 本地启动器（静态服务 + 可选自动打开图片/浏览器）
├── scripts/z_picedit_host.py # Host Bridge runner（本地 HTTP + 文件/meta 回传）
├── mcp/z_picedit_mcp.py      # MCP stdio 服务（Pillow）
├── tests/                    # 真实 E2E 测试与样例图
├── docs/                     # 产品、设计、UI、验证文档与截图
├── llms.txt                  # 给大语言模型的快速使用说明
└── pmmake.pms                # 工具项目发布描述
```

## 许可与上游

- 上游：miniPaint 5.0.1，作者 Vilius L.，MIT License（见 `MIT-LICENSE.txt`）。
- Z-PicEditor 改造部分沿用 MIT License；保留上游版权与许可声明。
