# Z-PicEditor 验证记录（verification）

## 环境

- Linux VM（环境 ID：vm），Node v22.24.0 / npm 10.9.9，Python 3.12.11，Pillow 10.4.0
- Chromium：`/usr/local/bin/chromium`，Playwright headless
- 构建：`npm ci`（541 packages，约 2 分钟）；`npm run build`（webpack 5.113.0，约 34 秒）

## 1. Web 界面真实浏览器 E2E

命令：`python3 tests/test_web_e2e.py`

实测步骤与结果：

1. 启动 `scripts/z_picedit.py --port 8791 --open tests/assets/sample.png`，HTTP 200。
2. 浏览器打开 `index.html?open=1`，自动加载 960×640 样例图；窗口标题为 `current.png - Z-PicEditor`。
3. 校验顶部 8 个快捷按钮全部存在。
4. 点击“调整大小”，弹出 miniPaint Resize 对话框；输入 480 并点击 Ok；画布变为 480×320。
5. 点击“⇄ 水平翻转”，画布保持 480×320，图层历史增加 Flip Layer。
6. 点击“完成并保存”，真实下载 `z-picedit-export.png`，输出图片为 480×320 PNG。
7. 调用 `window.ZPicEditor.exportDataURL('PNG')` 返回 `data:image/png;base64,...`。
8. 页面 `pageerror` 数量为 0。

结果：`WEB E2E PASS: load/open/quickbar/resize/flip/export/download/title`

## 2. MCP stdio 真实 JSON-RPC

命令：`python3 tests/test_mcp.py`

实测步骤与结果：

1. `initialize` 返回 `serverInfo.name = Z-PicEditor`、`protocolVersion = 2024-11-05`。
2. `ping` 返回 `{}`。
3. `tools/list` 返回 4 个工具：`z_picedit_info`、`z_picedit_edit_image`、`z_picedit_batch_edit`、`z_picedit_presets`。
4. `tools/call z_picedit_edit_image`：裁剪 600×400 → 宽 300 等比缩放 → 右转 90° → 水平翻转 → 亮度 +10% → 对比度 +5% → JPG q90；输出文件真实存在，尺寸 200×300，格式 JPEG。
5. `tools/call z_picedit_batch_edit`：2 个任务（PNG 128 宽、WEBP 256 宽）均成功。
6. `tools/call z_picedit_info`：读回输出尺寸 200×300。
7. 不存在的输入文件返回 `isError: true`。

结果：`MCP E2E PASS: initialize/ping/tools/list/edit/batch/info/error`

## 3. 截图证据（P0）

- `docs/screenshots/01_z_picedit_initial.png`：初始界面，已打开样例图
- `docs/screenshots/02_z_picedit_resize_dialog.png`：调整大小对话框
- `docs/screenshots/03_z_picedit_after_edit.png`：480×320 水平翻转结果
- `docs/screenshots/04_z_picedit_host_editor.png`：Host Bridge 包装页内嵌 Z-PicEditor 编辑界面（1440×900 单视口）
- `docs/screenshots/05_z_picedit_host_returned.png`：完成并返回后的宿主成功提示（1440×900 单视口）
- `docs/screenshots/06_pascal_host_demo_initial.png`：Lazarus 宿主 Demo 初始界面（1060×760 单窗口；下拉默认 z-picedit，日志三条 all ready：z-picedit / paintfe-lf / lazpaint）
- `docs/screenshots/07_pascal_host_demo_after_return.png`：Pascal 宿主刷新为 480×320 预览并显示回传字段（1060×760 单窗口）
- `docs/screenshots/08_pascal_host_demo_cancelled.png`：Pascal 宿主收到取消并保留原图（1060×760 单窗口）
- `docs/screenshots/09_z_picedit_host_window.png`：独立 Chromium app 编辑窗口，顶栏「完成并返回 / 取消并返回」（1440×900 单窗口）
- `docs/ImageEditorPool/screenshots/02_lazpaint_host_editor.png`、`04_paintfe_host_editor.png`：原生编辑器改版按钮与真实笔迹
- `docs/ImageEditorPool/screenshots/03_host_demo_after_return.png`、`05_host_demo_after_return_paintfe.png`：原生编辑器返回后宿主刷新

## 4. Z-AgentHub 真实端到端

命令：`python tests/agenthub_e2e.py --agenthub <Z-AgentHub目录>`

实测结果（6/6 PASS）：

1. 复制 `z_agenthub.json` 到临时目录，只在副本中注册 `z-picedit` MCP 服务；Z-AgentHub `HubConfig` 识别成功（servers=7）。
2. 通过 Z-AgentHub 自身 `hub_mcp.add_stdio_mcp_tools` 连接 `mcp/z_picedit_mcp.py`，注册 4 个工具全部成功（`ok=True registered=4`）。
3. 通过 Z-AgentHub `ToolRegistry.call` 调用 `z_picedit_edit_image`：宽 240 等比缩放 → 右转 90° → 水平翻转 → 亮度 +8% → JPG；输出真实文件 160×240 JPEG。
4. 调用 `z_picedit_info` 读回 width=160、height=240。
5. 调用 `z_picedit_presets` 返回 `avatar-256` 等预设。
6. 原 `z_agenthub.json` SHA-256 前后一致，未被修改。

结论：`SUMMARY: 6/6 PASS`，满足工具工艺 MCP 默认接入 Z-AgentHub 的真实后台链路要求。

## 5. Windows 交叉验证

- `python tests/test_mcp.py`：`MCP E2E PASS: initialize/ping/tools/list/edit/batch/info/error`。
- `python scripts/z_picedit.py --no-browser --port 8795 --print-url`：返回 `http://127.0.0.1:8795/index.html`，rc=0。
- `pmmake.exe pmmake.pms --dry-run`：rc=0，`projects=0 dproj=0 lpi=0 failed=0 warnings=1`（本仓库为 Web + Python 工具，无 Pascal 工程，pms 作为项目描述登记）。
- Web UI 浏览器实测在 Linux `vm` 完成（见 §1）；Windows 未重跑浏览器截图。

## 6. Host Bridge 真实协议 E2E（v0.2.0）

命令：`python3 tests/test_host_bridge.py`

1. 启动 `scripts/z_picedit_host.py`（`--no-browser`），Playwright 打开 `z-picedit-host.html`；iframe 加载 960×640 样例图。
2. iframe 内点击调整大小 480 → 水平翻转 →「完成并返回」。
3. 宿主包装页收到 `postMessage` 并 POST `/__zpe_result__`；runner 写出 PNG 与 meta：`status=ok`、`format=png`、`480×320`、`bytes=94298`，输出文件真实存在。
4. 取消流程：点击宿主栏「取消并返回」，meta 为 `status=cancelled`，且不产生输出文件。
5. 页面 `pageerror` 数量为 0。

结果：`HOST BRIDGE E2E PASS: ok resize/flip/return/480x320 + cancel/no-output`

## 7. Pascal/Lazarus 宿主端到端（v0.2.0）

环境：Linux Xvfb `:99.0`，Lazarus 4.2.0 / FPC 3.2.2，`ImageEditorPool/demo/bin/HostEditorDemo` 已重新编译。

命令：`DISPLAY=:99.0 python3 tests/test_pascal_host_e2e.py`

1. 启动 Lazarus LCL 宿主 Demo（`.lfm/.pas` 成对），默认编辑器下拉项为 `z-picedit`，日志显示 `z-picedit（已就绪）`。
2. xdotool 点击宿主「编辑图片」；宿主按统一协议拉起 `Z-PicEditor/host/z-picedit-host`，参数含 `--return-output` 与 `--return-meta`。
3. 通过 CDP 驱动嵌入的 Z-PicEditor：调整大小 480 → 水平翻转 →「完成并返回」；宿主包装页显示「已返回到 Pascal 宿主」。
4. 宿主 `TImageEditorPool.EditImage` 读取 meta：`status=ok`、`480×320`、`94298` 字节；日志输出「返回状态：ok」「返回图片：…（480×320，94298 字节，格式 png）」。
5. 宿主预览从 960×640 样例图刷新为 480×320 水平翻转结果（截图 07）。

结果：`PASCAL HOST E2E PASS: /tmp/editor_pool_…png 480 320 94298`

## 8. 交互式 GUI 闭环验证（v0.2.1，三编辑器全部改造）

目标：宿主点击按钮后必须弹出**专业编辑器 GUI**，用户在编辑器里真实绘制/编辑，完成后点击编辑器自己的返回按钮；取消则不改原图。不是只调用图片处理 API。

### 8.1 Z-PicEditor（Chromium 独立编辑窗口）

- 真机启动：`HostEditorDemo` 默认选择 `z-picedit` → 点击「编辑图片」→ `z_picedit_host.py` 以 `/usr/local/bin/chromium --app=... --window-size=1440,900 --test-type` 打开独立编辑窗口，窗口标题 `Z-PicEditor · Pascal 宿主内置图片编辑器`；顶栏固定「完成并返回」「取消并返回」，截图 09。
- 完成路径：`DISPLAY=:99 python3 tests/test_pascal_host_e2e.py` 真实点击宿主「编辑图片」→ 包装页内调整大小 480 → 水平翻转 → 点击顶栏 `#host-finish` → 宿主收到 `status=ok`、`480×320`、`94298` 字节，截图 07；窗口返回后自动关闭。
- 取消路径：`DISPLAY=:99 python3 tests/test_pascal_host_cancel_e2e.py` 打开后点击顶栏 `#host-cancel` → meta `status=cancelled`、无输出图片、宿主日志「返回状态：cancelled（直接关闭编辑器，未修改宿主图片）」，截图 08。

结果：`PASCAL HOST E2E PASS` 与 `PASCAL HOST CANCEL E2E PASS` 均通过。

### 8.2 PaintFE-LF 与 LazPaint（ImageEditorPool 原生 GUI）

命令：`python3 ImageEditorPool/tests/test_pool_editors_e2e.py`（仓库内同步副本：`tests/test_pool_editors_e2e.py`）

测试真实启动 Lazarus 宿主，下拉切换 PaintFE-LF / LazPaint，打开原生 GUI 后用画笔工具绘制真实笔迹，再点击编辑器自己的「完成并返回」或「取消并返回」：

| 编辑器 | 完成返回 | 取消返回 |
| --- | --- | --- |
| PaintFE-LF | 960×640、39317 字节、`changed=2378px`（笔迹真实写入导出图） | `status=cancelled`，无输出图片 |
| LazPaint | 960×640、34588 字节、`changed=2062px`（笔迹真实写入导出图） | `status=cancelled`，无输出图片 |

结果：`POOL INTERACTIVE GUI E2E PASS: paintfe-lf + lazpaint (finish/cancel)`。

实现补充：PaintFE-LF 新增「取消并返回」按钮与宿主模式窗口标题，并修复宿主返回导出时忽略实时工具预览的问题（`src/io.rs` 在存在 live preview 时跳过 deep-pixel 快速路径，改用带预览的合成）；LazPaint 在顶部工具栏并排新增「取消并返回」。两个原生二进制均已重新编译并替换到 `ImageEditorPool/third_party/`。相关补丁与说明归档在 `docs/ImageEditorPool/`。

## 9. 结论

Web 工具、MCP、Host Bridge 与 Pascal/Lazarus 宿主四路径均真实跑通；Z-AgentHub 标准后台链路 6/6 通过；ImageEditorPool 的 3 个编辑器选项（z-picedit 默认、paintfe-lf、lazpaint）均可真实拉起、编辑、完成返回并刷新宿主预览；v0.2.1 起三者全部完成「弹出专业 GUI → 用户交互编辑 → 点编辑器按钮完成/取消 → 返回宿主」的交互闭环，并通过真实画笔绘制、按钮点击、像素差异校验端到端验证。Z-PicEditor 作为新增选项与现有编辑器并存，不替换已有选项。发布回读记录见 WorkLog 与 `pmmake.pms`。
