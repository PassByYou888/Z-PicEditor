# 平台兼容性

| 平台 | Web UI | 启动器 | MCP 服务 | 层级 |
| --- | --- | --- | --- | --- |
| Linux x86_64 | Chromium 实测通过 | Python 3.12 标准库实测通过 | Python 3.12 + Pillow 10.4 实测通过 | L1 真实运行 |
| Windows | 理论可用（浏览器/WebView） | Python 3.13 启动器实测通过 | Python 3.13 + Pillow 13.0 实测通过 | L1 启动器/MCP 实测，UI 未重跑 |
| macOS | 理论可用 | Python 3 理论可用 | Python 3 + Pillow 理论可用 | 未实测 |

## 运行依赖

- 浏览器：现代 Chromium/Firefox/Safari，支持 Canvas 与 ES2020（Web UI 运行无需 Node）。
- Python：3.10+（启动器仅用标准库）；MCP 需要 `Pillow >= 9.0`。
- 构建前端源码（可选）：Node.js 22 / npm 10，`npm ci && npm run build`。
- 自动化测试（可选）：Playwright + Chromium（路径默认 `/usr/local/bin/chromium`，可按环境修改）。
