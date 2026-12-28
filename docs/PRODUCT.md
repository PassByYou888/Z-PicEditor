# Z-PicEditor 产品说明（PRODUCT）

## 一句话定位

Z-PicEditor 是给 Z 系宿主桌面应用直接嵌入的**日常图片编辑器**：轻量、界面友好、开箱即用，重点解决缩放、旋转、翻转、裁剪、基础调色与格式导出，不做 Photoshop 级复杂合成。

## 目标用户与场景

- **Z 系桌面应用用户**：在宿主里查看图片时，一键拉起 Z-PicEditor，编辑完成后点击“完成并返回”把结果交回宿主刷新。
- **日常办公用户**：改图尺寸、转方向、裁剪、调亮、导出 JPG/PNG/WEBP。
- **自动化/Agent 场景**：通过 MCP 工具批量裁剪、缩放、转换格式，或读取图片信息。

## 核心需求

1. 作为 ImageEditorPool 多编辑器选项池的**新增可选项**，与 PaintFE-LF、LazPaint 并存供用户选择，不替换已有编辑器。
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
- 完成 GitHub/Gitee v0.2.0 发布、zpascal.net 透明推送、知识库回写、Z-UpdateCenter 登记更新。
