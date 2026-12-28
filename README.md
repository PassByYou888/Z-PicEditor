# Z-PicEditor

Z-PicEditor 是基于 [miniPaint 5.0.1](https://github.com/viliusle/miniPaint)（MIT）改造的**日常图片编辑器**，面向 Z 系桌面应用/宿主应用的内置图片编辑场景。它不是 Photoshop 替代品，而是把日常最高频的“打开图片 → 调整大小 → 旋转/翻转 → 基础调色 → 导出”集中到清晰、友好的界面中。

## 核心能力

- 顶部 **Z-PicEditor 快捷栏**：打开图片、调整大小、左转/右转、水平/垂直翻转、色阶、自然饱和度。
- **完成并导出**：一键导出 PNG / JPG / WEBP；嵌入宿主（`?zhost=1`）时按钮变为“完成并返回”，通过 `postMessage` 回传 Blob。
- 保留 miniPaint 的完整编辑能力：图层、选区、画笔、裁剪、滤镜、历史记录等。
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

截图仅截取 Z-PicEditor 单窗口客户区，无系统任务栏、无鼠标指针、无豆包或账号信息。

## 宿主集成（Linux / WebView / iframe）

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
python3 tests/test_web_e2e.py   # 需要 Playwright + Chromium
python3 tests/agenthub_e2e.py   # 真实 Z-AgentHub 端到端（需 Z-AgentHub 目录）
```

## 目录结构

```text
Z-PicEditor/
├── index.html                # 入口页面（Z-PicEditor 品牌化）
├── z-picedit.css / .js       # 顶部快捷栏、宿主桥接、导出逻辑
├── dist/                     # 已构建前端 bundle
├── src/                      # miniPaint 源码（main.js 暴露 ZApp/ZGUI）
├── scripts/z_picedit.py      # 本地启动器（静态服务 + 可选自动打开图片/浏览器）
├── mcp/z_picedit_mcp.py      # MCP stdio 服务（Pillow）
├── tests/                    # 真实 E2E 测试与样例图
├── docs/                     # 产品、设计、UI、验证文档与截图
├── llms.txt                  # 给大语言模型的快速使用说明
└── pmmake.pms                # 工具项目发布描述
```

## 许可与上游

- 上游：miniPaint 5.0.1，作者 Vilius L.，MIT License（见 `MIT-LICENSE.txt`）。
- Z-PicEditor 改造部分沿用 MIT License；保留上游版权与许可声明。
