# Z-PicEditor 产品说明（PRODUCT）

## 一句话定位

Z-PicEditor 是**独立图片编辑器工具项目**，同时是**可被 API/宿主调用的图片编辑器**：既可以作为独立工具直接打开、编辑、保存，也可以接入其他 APP 作为内置编辑器。轻量、界面友好、开箱即用，重点解决缩放、旋转、翻转、裁剪、基础调色与格式保存，不做 Photoshop 级复杂合成。

双形态边界：

- **独立工具形态**：`z-piceditor` / `z-piceditor.cmd` 直接启动，默认独立 Chromium app 窗口，编辑器内「完成并保存」或 `Ctrl+S` 导出图片；不依赖宿主进程或集成代码。
- **API/宿主调用形态**：Host Bridge（`--return-output/--return-meta`）、iframe/WebView `postMessage`、页面 API、MCP stdio；宿主调起后用户编辑并点「完成并返回」。

## 目标用户与场景

- **Z 系桌面应用用户**：在宿主里查看图片时，一键拉起 Z-PicEditor，编辑完成后点击“完成并返回”把结果交回宿主刷新。
- **日常办公用户**：改图尺寸、转方向、裁剪、调亮、导出 JPG/PNG/WEBP。
- **自动化/Agent 场景**：通过 MCP 工具批量裁剪、缩放、转换格式，或读取图片信息。

## 核心需求

1. 换掉此前反复使用的 PaintFE/LazPaint，提供新的编辑器选择。
2. 不追求重型能力，必须有**实用日常功能**并集成到界面顶部，用户无需翻菜单。
3. 界面友好、启动简单、容易嵌入 Linux 宿主。
4. 按 Z 系标准开源工具生产工艺交付：可运行工具、MCP、文档、截图、双平台发布、站点透明推送、知识库归档。

## 产品范围

### 做

- 打开本地图片并在画布中编辑。
- 顶部快捷栏暴露：打开图片、调整大小、左转、右转、水平翻转、垂直翻转、色阶、自然饱和度。
- 保留完整的图层、画笔、选区、裁剪、滤镜、历史等底层能力。
- 一键导出 PNG/JPG/WEBP，自动下载；宿主嵌入模式下回传 Blob。
- MCP 无界面编辑：信息查询、单图编辑、批量编辑、尺寸预设。
- 本地静态服务，图片不离开本机。

### 不做

- 不做 Photoshop 级复杂合成、专业印刷色彩管理、3D/视频编辑。
- 不提供云存储、账号体系、在线 AI 生图服务。
- 不强制依赖 Windows：Web 前端跨平台，Linux 宿主可直接通过 WebView/浏览器嵌入。

## 成功标准（DoD）

- Web UI 真实打开图片、执行缩放/翻转/导出，输出文件尺寸正确。
- MCP 的 initialize / ping / tools/list / tools/call 全部真实跑通。
- 单窗口/单视口截图（Web 编辑、宿主桥接、Pascal 宿主）无敏感信息。
- 具备 PRODUCT / DESIGN / UI_DESIGN / verification / llms.txt / pmmake.pms。
- v0.2.0：Host Bridge + Pascal/Lazarus 宿主单元 + ImageEditorPool 默认候选接入，真实端到端完成返回与宿主刷新。
- v0.2.1：宿主顶栏固定「完成并返回 / 取消并返回」、独立 Chromium app 编辑窗口与返回后自动关闭；三编辑器池（Z-PicEditor / PaintFE-LF / LazPaint）统一交互式 GUI 编辑与完成/取消返回，真实画笔绘制 + 按钮点击 + 像素变化验证通过。
- v0.2.2：明确定位为「独立工具 + API/宿主调用的编辑器」双形态项目；新增顶层启动脚本、独立 app 窗口启动与 `Ctrl+S` 保存，站点归入「工具与应用」分类。
- 完成 GitHub/Gitee 发布、zpascal.net 透明推送、知识库回写、Z-UpdateCenter 登记更新。
