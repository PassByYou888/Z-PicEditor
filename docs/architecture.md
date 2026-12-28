# Z-PicEditor 架构与集成边界

```mermaid
flowchart LR
    Host[宿主应用 / 浏览器 / WebView] -->|HTTP 127.0.0.1| Launcher[scripts/z_picedit.py 本地静态服务]
    Launcher --> UI[Z-PicEditor Web UI index.html + dist/bundle.js]
    UI --> Bridge[z-picedit.js 快捷栏 / 导出 / postMessage 桥接]
    Bridge -->|Blob 回传| Host

    Agent[Z-AgentHub / LM Studio / 其他 MCP Host] -->|MCP stdio JSON-RPC| MCP[mcp/z_picedit_mcp.py]
    MCP --> Pillow[Pillow 图像引擎]
    Pillow --> Files[本地图片文件]
```

## 形态说明

- **Web 工具形态**：单页前端（miniPaint 5.0.1 改造）+ Python 标准库静态服务；无桌面原生窗口壳，Linux/macOS/Windows 浏览器与 WebView 均可运行。
- **MCP 服务形态**：独立 Python stdio 进程，由 Z-AgentHub 或其他 MCP Host 作为标准子进程拉起；不自定义私有协议。
- **宿主嵌入**：宿主（含 Linux WebView 宿主、Pascal/Python/Electron 等）通过 iframe/WebView 加载 `index.html?zhost=1`，监听 `postMessage` 接收 `z-picedit:result` 的 `Blob`；宿主自身负责保存/展示返回图片。
- **多进程边界**：本工具不包含 Z 系主进程/子进程 APP 编排逻辑；若接入 Z 系桌面宿主，宿主侧的进程拉起与 LingoFuse/zShell 由宿主按 Z 系集成工艺负责，本工具只暴露标准 MCP 与 Web 页面桥接接口。
- **Pascal 接入**：通过 MCP 标准 JSON-RPC（可用任何语言实现客户端）或 WebView 页面的 `window.miniPaint.open / export` 与 `postMessage` 协议接入；本仓库不包含 Pascal 源码，因此 `pmmake.pms` 仅作为工具项目描述文件登记，实际构建/测试入口为 `npm run build` 与 `tests/*.py`。

## 状态与错误

- Web 空状态：未打开图片时显示 miniPaint 空白画布；启动器 `--open` 失败时在 stderr 警告，页面弹出 Toast。
- MCP 错误：参数校验失败、文件不存在、输出格式不支持均返回 `isError: true` 与中文错误信息；批量编辑逐项收集错误。
- 截图/日志：不包含本机盘符路径、账号、Token 或系统信息。
