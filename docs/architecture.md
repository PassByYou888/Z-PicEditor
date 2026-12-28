# Z-PicEditor 架构与集成边界

```mermaid
flowchart LR
    Host[宿主应用 / 浏览器 / WebView] -->|HTTP 127.0.0.1| Launcher[scripts/z_picedit.py 本地静态服务]
    Launcher --> UI[Z-PicEditor Web UI index.html + dist/bundle.js]
    UI --> Bridge[z-picedit.js 快捷栏 / 导出 / postMessage 桥接]
    Bridge -->|Blob 回传| Host

    Pascal[Pascal/Lazarus 宿主 或 ImageEditorPool] -->|--return-output / --return-meta| HostRunner[host/z-picedit-host + scripts/z_picedit_host.py]
    HostRunner -->|本地随机端口 HTTP| HostPage[z-picedit-host.html]
    HostPage -->|iframe ?zhost=1&open=1| UI
    HostRunner -->|写出图片 + meta.json| Pascal

    Agent[Z-AgentHub / LM Studio / 其他 MCP Host] -->|MCP stdio JSON-RPC| MCP[mcp/z_picedit_mcp.py]
    MCP --> Pillow[Pillow 图像引擎]
    Pillow --> Files[本地图片文件]
```

## 形态说明

- **Web 工具形态**：单页前端（miniPaint 5.0.1 改造）+ Python 标准库静态服务；无桌面原生窗口壳，Linux/macOS/Windows 浏览器与 WebView 均可运行。
- **MCP 服务形态**：独立 Python stdio 进程，由 Z-AgentHub 或其他 MCP Host 作为标准子进程拉起；不自定义私有协议。
- **宿主嵌入（两种方式）**：
  - Host Bridge：宿主按 `<host> <source> --return-output <out> --return-meta <meta>` 拉起 `host/z-picedit-host`；包装页嵌入 `index.html?zhost=1&open=1`，完成/取消结果由 runner 写成图片与 meta JSON，无需 WebKit 库。
  - iframe/WebView：宿主直接加载 `index.html?zhost=1`，监听 `postMessage` 接收 `z-picedit:result` 的 `Blob`。
- **多进程边界**：本工具不包含 Z 系主进程/子进程 APP 编排逻辑；若接入 Z 系桌面宿主，宿主侧的进程拉起与 LingoFuse/zShell 由宿主按 Z 系集成工艺负责，本工具只暴露标准 MCP 与 Web 页面桥接接口。
- **Pascal 接入**：`pascal/ZPicEditorHost.pas` 实现 Host Bridge 拉起与 meta 解析；`ImageEditorPool` 已将 `z-picedit` 登记为默认 `iekWeb` 候选。Pascal 示例与验证见 `docs/host-integration.md` 与 `tests/test_pascal_host_e2e.py`。

## 状态与错误

- Web 空状态：未打开图片时显示 miniPaint 空白画布；启动器 `--open` 失败时在 stderr 警告，页面弹出 Toast。
- MCP 错误：参数校验失败、文件不存在、输出格式不支持均返回 `isError: true` 与中文错误信息；批量编辑逐项收集错误。
- 截图/日志：不包含本机盘符路径、账号、Token 或系统信息。
