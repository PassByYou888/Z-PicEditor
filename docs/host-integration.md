# Z-PicEditor 宿主集成指南（Linux / Pascal / Lazarus）

Z-PicEditor 提供两条宿主集成路径，按宿主形态选择：

- **Host Bridge（推荐，v0.2.0 新增）**：Linux 桌面应用、Pascal/Lazarus 及无 WebView 依赖的任意宿主；按统一返回协议拉起 `host/z-picedit-host`，完成编辑后读取输出图片与 meta JSON。
- **iframe / WebView 嵌入**：Electron、Qt WebEngine、已有 WebView 的宿主；内嵌 `index.html?zhost=1`，监听 `postMessage` 的 `z-picedit:result`。

Host Bridge 使用系统浏览器承载编辑器窗口，不依赖 WebKitGTK；宿主只需要能启动子进程、等待退出并读取文件。

## 1. 统一返回协议

宿主启动：

```bash
<Z-PicEditor>/host/z-picedit-host <source-image> \
  --return-output <out.png> \
  --return-meta <out.png.meta.json>
```

编辑窗口顶部显示「Z-PicEditor · 宿主内置图片编辑器」，内含 iframe 加载的 Z-PicEditor（`index.html?zhost=1&open=1`）。

用户操作与结果：

| 用户操作 | 输出文件 | meta `status` |
| --- | --- | --- |
| 点击 Z 快捷栏「完成并返回」 | 写出编辑后的图片 | `ok` |
| 点击宿主栏「取消并返回」或关闭窗口 | 不写输出文件 | `cancelled` |
| 找不到源图、写入失败、超时 | 可能不存在 | `error`（`message` 说明原因） |

meta 示例：

```json
{
  "version": "1.0",
  "status": "ok",
  "output": "/tmp/out.png",
  "source": "/path/to/source.png",
  "format": "png",
  "width": 480,
  "height": 320,
  "bytes": 94298,
  "message": "",
  "unix_ms": 1798452151214,
  "fileName": "z-picedit-export.png"
}
```

## 2. 桥接流程

```text
Pascal / 任意宿主
  └─ 启动 host/z-picedit-host <source> --return-output <out> --return-meta <meta>
       └─ scripts/z_picedit_host.py 启动本地 HTTP 服务（127.0.0.1 随机端口）
            └─ 系统浏览器 / Chromium 打开 z-picedit-host.html
                 └─ iframe 加载 index.html?zhost=1&open=1（/__zopen__/current 读取源图）
                      └─ 点击「完成并返回」
                           └─ z-picedit.js postMessage({type:'z-picedit:result', blob})
                                └─ host wrapper POST Blob 到 /__zpe_result__
                                     └─ runner 写出图片与 meta，退出
  └─ 宿主解析 meta：status=ok → 加载 output 刷新预览
```

桥接脚本支持：

- `--no-browser`：不自动打开浏览器（用于自动化测试或宿主自行打开 URL）
- `--browser <path>` 或环境变量 `BROWSER`：指定浏览器
- `--host` / `--port`：本地服务监听地址与端口（默认 `127.0.0.1` 随机端口）
- `--timeout <seconds>`：等待用户完成的最长时间（默认 900 秒）

## 3. Pascal / Lazarus 接入

### 3.1 使用 Z-PicEditor 自带单元

复制 `pascal/ZPicEditorHost.pas` 到宿主工程，或把 `pascal/` 加入搜索路径：

```pascal
uses ZPicEditorHost;

procedure TMainForm.EditCurrentImage;
var
  R: TZPicEditorResult;
  OutFile: string;
begin
  OutFile := GetTempDir(False) + 'myapp-edited.png';
  R := EditImageWithZPicEditor(CurrentImageFile, OutFile);
  if R.Success then
    LoadImageForPreview(R.OutputFile)          // 宿主刷新预览
  else if R.Cancelled then
    ShowMessage('已取消编辑，保留原图')
  else
    ShowMessage('编辑失败：' + R.Message);
end;
```

`TZPicEditorResult` 字段：`Success`、`Cancelled`、`Status`、`OutputFile`、`SourceFile`、`Format`、`Message`、`Width`、`Height`、`Bytes`、`MetaFile`。

查找桥接脚本的顺序：环境变量 `Z_PICEDIT_HOST` / `Z_PICEDIT_BIN` → `PATH` 中的 `z-picedit-host` → 宿主可执行文件相对目录向上查找 `Z-PicEditor/host/z-picedit-host`。

### 3.2 接入 ImageEditorPool 多编辑器选项池

`ImageEditorPool/src/ImageEditorPool.pas` 已登记 3 个就绪选项，默认优先选择 `z-picedit`；**Z-PicEditor 是新增选项，不替换已有 PaintFE-LF / LazPaint**：

- `z-picedit`：Z-PicEditor（日常图片编辑·Web 引擎，`iekWeb`，默认）
- `paintfe-lf`：PaintFE-LF（轻量原生 GUI，`iekNative`）
- `lazpaint`：LazPaint（原生矢量/位图，`iekNative`）

```pascal
FPool := TImageEditorPool.Create;
FPool.RegisterBuiltins;                         // 登记 z-picedit / paintfe-lf / lazpaint
R := FPool.EditImage('z-picedit', SourceFile, OutputFile);  // 也可传 paintfe-lf 或 lazpaint
```

- `ResolveExecutable` 会依次检查环境变量（`Z_PICEDIT_HOST` / `PAINTFE_LF_BIN` / `LAZPAINT_BIN`）、`PATH`、相对路径（相对 `demo/bin` 宿主程序；`z-picedit` 为 `../../../Z-PicEditor/host/z-picedit-host`）。
- 宿主 Demo 初始日志应同时出现 `z-picedit（已就绪）`、`paintfe-lf（已就绪）`、`lazpaint（已就绪）`，并通过下拉框切换；三者在同一 `--return-output / --return-meta` 协议下分别验证 `status=ok` 并刷新宿主预览。

## 4. Linux 验证与截图

真实链路：Lazarus LCL 宿主（`.lfm/.pas` 成对）→ 点击「编辑图片」→ Z-PicEditor 宿主窗口调整大小 480 → 水平翻转 → 完成并返回 → 宿主刷新预览。

- `docs/screenshots/04_z_picedit_host_editor.png`：宿主包装页内嵌 Z-PicEditor 编辑初始界面
- `docs/screenshots/05_z_picedit_host_returned.png`：完成并返回后的宿主成功提示（480×320）
- `docs/screenshots/06_pascal_host_demo_initial.png`：Lazarus 宿主 Demo 初始界面（默认选择 z-picedit）
- `docs/screenshots/07_pascal_host_demo_after_return.png`：宿主收到 `status=ok` 并刷新为 480×320 预览

截图均为单窗口或单页面视口，不含任务栏、通知、鼠标、账号或机器信息。

## 5. 自动化测试

```bash
# 1) Host Bridge（浏览器包装页 + 完成/取消协议）
python3 tests/test_host_bridge.py

# 2) Pascal/Lazarus 宿主端到端（需已构建 ImageEditorPool/demo/bin/HostEditorDemo）
DISPLAY=:99.0 python3 tests/test_pascal_host_e2e.py

# 3) 多编辑器选项池：宿主下拉切换 PaintFE-LF / LazPaint 并完成返回
DISPLAY=:99.0 python3 tests/test_pool_editors_e2e.py
```

测试覆盖：尺寸调整、水平翻转、完成回传 `status=ok`、取消回传 `status=cancelled` 且不产生输出文件、Pascal 宿主读取 meta 并刷新预览；以及多编辑器池中 `paintfe-lf`（960×640，37,067 字节）与 `lazpaint`（960×640，27,796 字节）的真实宿主下拉切换返回。