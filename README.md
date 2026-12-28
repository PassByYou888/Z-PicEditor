# Z-PicEditor

Z-PicEditor 是基于 [miniPaint 5.0.1](https://github.com/viliusle/miniPaint)（MIT）改造的**日常图片编辑器**，面向 Z 系桌面应用/宿主应用的内置图片编辑场景。它不是 Photoshop 替代品，而是把日常最高频的“打开图片 → 调整大小 → 旋转/翻转 → 基础调色 → 导出”集中到清晰、友好的界面中。

## 核心能力

- 顶部 **Z-PicEditor 快捷栏**：打开图片、调整大小、左转/右转、水平/垂直翻转、色阶、自然饱和度。
- **完成并导出**：一键导出 PNG / JPG / WEBP；嵌入宿主（`?zhost=1`）时按钮变为“完成并返回”，通过 `postMessage` 回传 Blob。
- 保留 miniPaint 的完整编辑能力：图层、选区、画笔、裁剪、滤镜、历史记录等。
- **Pascal/Lazarus 宿主桥接**：`host/z-picedit-host` + `pascal/ZPicEditorHost.pas`，按统一 `--return-output/--return-meta` 协议完成并返回，不依赖 WebKit。
- 配套 **MCP stdio 服务**（Pillow 后端）：无界面裁剪、缩放、旋转、翻转、亮度/对比度/饱和度/锐度调整与批量编辑。
- **本地运行**：Python 标准库静态服务器，图片不上传云端。

## 快速开始

```bash
cd Z-PicEditor
python3 scripts/z_picedit.py --open tests/assets/sample.png
```

不带参数则打开空白编辑器：

```bash
python3 scripts/z_picedit.py --port 8765
```

MCP 依赖 Pillow（测试环境已安装 10.4.0）：

```bash
pip install pillow
python3 mcp/z_picedit_mcp.py
```

## 截图

**初始界面**

![初始界面](docs/screenshots/01_z_picedit_initial.png)

**调整大小对话框**

![调整大小](docs/screenshots/02_z_picedit_resize_dialog.png)

**编辑后（缩放 480 + 水平翻转）**

![编辑后](docs/screenshots/03_z_picedit_after_edit.png)

**宿主包装页内嵌编辑（Host Bridge）**

![宿主编辑](docs/screenshots/04_z_picedit_host_editor.png)

**完成并返回后的宿主成功提示**

![返回提示](docs/screenshots/05_z_picedit_host_returned.png)

**Lazarus 宿主 Demo 初始界面（默认选择 z-picedit）**

![Pascal宿主初始](docs/screenshots/06_pascal_host_demo_initial.png)

**Lazarus 宿主收到 status=ok 并刷新为 480×320 预览**

![Pascal宿主刷新](docs/screenshots/07_pascal_host_demo_after_return.png)

截图仅截取 Z-PicEditor 单窗口客户区、单页面视口或 Lazarus 宿主单窗口，无系统任务栏、无鼠标指针、无豆包或账号信息。

## 宿主集成（Linux / Pascal / WebView / iframe）

### 方式 A：Host Bridge（推荐，Pascal/Lazarus 与 Linux 宿主）

```bash
host/z-picedit-host <source.png> --return-output /tmp/out.png --return-meta /tmp/out.png.meta.json
```

在编辑器顶部点击「完成并返回」后写出图片与 meta（`status=ok`）；点击「取消并返回」写入 `status=cancelled` 且不产生输出文件。

Pascal 宿主可直接使用 `pascal/ZPicEditorHost.pas`：

```pascal
uses ZPicEditorHost;
R := EditImageWithZPicEditor('input.png', '/tmp/out.png');
if R.Success then LoadImageForPreview(R.OutputFile);
```

也可直接接入 `ImageEditorPool` 多编辑器选项池：**Z-PicEditor 是新增的可选项，不替换已有编辑器**。当前下拉框提供 3 个就绪选项，默认 `z-picedit`：

- `z-picedit`：Z-PicEditor（日常图片编辑·Web 引擎，默认）
- `paintfe-lf`：PaintFE-LF（轻量原生 GUI）
- `lazpaint`：LazPaint（原生矢量/位图）

三者统一按 `--return-output / --return-meta` 协议回传图片与状态，可在宿主下拉框自由切换。详见 `docs/host-integration.md`。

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
DISPLAY=:99.0 python3 tests/test_pascal_host_e2e.py  # Pascal 宿主端到端
python3 tests/agenthub_e2e.py        # 真实 Z-AgentHub 端到端（需 Z-AgentHub 目录）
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
