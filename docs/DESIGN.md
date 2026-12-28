# Z-PicEditor 技术设计（DESIGN）

## 上游基线

- miniPaint 5.0.1，commit `5e7a1891fa9e99de86a4c7abb89e9845cbe32c4c`，MIT。
- 前端技术栈：Webpack 5 + 原生 JS + Canvas；预构建产物位于 `dist/`。

## 架构

```text
宿主应用 / 浏览器 / WebView
        │  HTTP (127.0.0.1)
        ▼
scripts/z_picedit.py ─── 静态文件服务 ───► index.html
                                            ├── dist/bundle.js（miniPaint + main.js 暴露 ZApp/ZGUI）
                                            ├── z-picedit.css（品牌与快捷栏样式）
                                            └── z-picedit.js（快捷操作 / 导出 / 宿主桥接）

外部 Agent / Z-AgentHub
        │  MCP stdio JSON-RPC
        ▼
mcp/z_picedit_mcp.py ─── Pillow ───► 真实图片文件（裁剪/缩放/旋转/翻转/调色/格式转换）
```

## 前端改造点

1. `src/js/main.js`
   - 初始化完成后暴露 `window.ZApp`、`window.ZGUI`，并派发 `z-picedit-ready`。
2. `index.html`
   - 品牌化为 Z-PicEditor，引入 `z-picedit.css` 与 `z-picedit.js`。
3. `z-picedit.js`
   - 注入顶部品牌区、快捷操作栏、导出格式与“完成并导出/完成并返回”按钮。
   - 快捷操作通过 `ZApp.GUI.GUI_menu.emit('select_target', target, {target})` 调用 miniPaint 原生模块：
     - `file/open.open_file`
     - `image/resize.resize`
     - `image/rotate.left` / `image/rotate.right`
     - `image/flip.horizontal` / `image/flip.vertical`
     - `image/adjust.levels`
     - `image/vibrance.vibrance`
   - 导出调用 `miniPaint.export({type, quality}) -> Blob`。
   - 标题中的 `miniPaint` 通过 MutationObserver 替换为 `Z-PicEditor`（保留品牌一致性）。
4. 本地启动器 `scripts/z_picedit.py`
   - 标准库 `http.server`；`--open IMAGE` 将指定图片映射到 `/__zopen__/current`，页面读取 `?open=1` 后自动 `miniPaint.open()`。
   - 无外部运行时依赖（MCP 与测试需要 Pillow/Playwright）。

## 宿主桥接协议

- 嵌入 URL：`index.html?zhost=1`（按钮文案变为“完成并返回”）。
- 点击完成按钮后：`window.parent.postMessage({ type: 'z-picedit:result', fileName, mime, blob }, '*')`。
- 宿主回传文件后自行展示/保存；页面同时触发 DOM 事件 `z-picedit-finish`。
- 页面 API：`window.ZPicEditor`（`action`、`exportBlob`、`exportDataURL`、`finish`、`toast`）。

## MCP 设计

- 传输：stdio，按行 JSON-RPC 2.0；支持 `initialize`、`notifications/initialized`、`ping`、`tools/list`、`tools/call`。
- 工具执行顺序：EXIF 校正 → 裁剪 → 调整大小 → 旋转（正数顺时针）→ 翻转 → 亮度/对比度/饱和度/锐度（百分比增量）→ 保存。
- 错误处理：参数校验失败返回 `isError: true` 与可读信息；批量模式收集逐项错误而不中断。
- 输出：自动创建输出目录；JPG 自动铺白底处理透明通道；PNG/JPG/WEBP 支持质量参数。

## 已知限制

- 浏览器端高级 AI/PSD 等能力来自上游 miniPaint，部分依赖浏览器特性；日常快捷路径不受影响。
- 依赖本地 Python 3 + Pillow（MCP）和现代 Chromium 内核（Web UI）。
- 不捆绑桌面窗口壳；Linux 宿主可用 WebView/CEF/浏览器嵌入。
