# Z-PicEditor 宿主集成指南（Linux / Pascal / Lazarus）

Z-PicEditor 提供两条宿主集成路径，按宿主形态选择：

- **Host Bridge（推荐，v0.2.0 新增）**：面向 Linux 桌面应用、Pascal/Lazarus 与无 WebView 依赖的任意宿主；宿主按统一返回协议拉起 `host/z-picedit-host`，完成后读取输出图片与 meta JSON。
- **iframe / WebView 嵌入**：面向 Electron、Qt WebEngine 或已有 WebView 的宿主；内嵌 `index.html?zhost=1`，监听 `postMessage` 的 `z-picedit:result`。

Host Bridge 使用系统 Chromium 以独立 `--app` 窗口承载编辑器（1440×900，无地址栏；`--test-type` 抑制浏览器提示条），不依赖 WebKitGTK；找不到 Chromium 时回退默认浏览器。宿主只需要能启动子进程、等待退出并读取文件。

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
| 点击宿主窗口顶栏「完成并返回」（或编辑器快捷栏同名按钮） | 写出编辑后的图片，成功后自动关闭编辑窗口 | `ok` |
| 点击宿主窗口顶栏「取消并返回」或关闭窗口 | 不写输出文件，并自动关闭窗口 | `cancelled` |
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

`ImageEditorPool/src/ImageEditorPool.pas` 已登记 `z-picedit` 候选项（`iekWeb`），默认优先选择：

```pascal
FPool := TImageEditorPool.Create;
FPool.RegisterBuiltins;                         // 含 z-picedit / paintfe-lf / lazpaint
R := FPool.EditImage('z-picedit', SourceFile, OutputFile);
```

`ResolveExecutable` 会依次检查环境变量 `Z_PICEDIT_HOST`、`PATH`、相对路径 `../../../Z-PicEditor/host/z-picedit-host`（相对 `demo/bin` 宿主程序）。

## 4. Linux 验证与截图

真实链路：Lazarus LCL 宿主（`.lfm/.pas` 成对）→ 点击「编辑图片」→ Z-PicEditor 宿主窗口调整大小 480 → 水平翻转 → 完成并返回 → 宿主刷新预览。

- `docs/screenshots/04_z_picedit_host_editor.png`：宿主包装页内嵌 Z-PicEditor 编辑初始界面。
- `docs/screenshots/05_z_picedit_host_returned.png`：完成并返回后的宿主成功提示（480×320）。
- `docs/screenshots/06_pascal_host_demo_initial.png`：Lazarus 宿主 Demo 初始界面（默认选择 z-picedit）。
- `docs/screenshots/07_pascal_host_demo_after_return.png`：宿主收到 `status=ok` 并刷新为 480×320 预览。
- `docs/screenshots/08_pascal_host_demo_cancelled.png`：宿主收到 `status=cancelled` 并保留原图。
- `docs/screenshots/09_z_picedit_host_window.png`：独立 Chromium app 编辑窗口（顶栏「完成并返回 / 取消并返回」）。

截图均为单窗口或单页面视口，不含任务栏、通知、鼠标、账号或机器信息。

## 5. 自动化测试

```bash
# 1) Host Bridge（浏览器包装页 + 完成/取消协议）
python3 tests/test_host_bridge.py

# 2) Pascal/Lazarus 宿主端到端（需已构建 ImageEditorPool/demo/bin/HostEditorDemo）
DISPLAY=:99.0 python3 tests/test_pascal_host_e2e.py
DISPLAY=:99.0 python3 tests/test_pascal_host_cancel_e2e.py

# 3) 多编辑器池交互式 GUI 端到端（PaintFE-LF / LazPaint 真实绘制 + 完成/取消按钮）
python3 ../ImageEditorPool/tests/test_pool_editors_e2e.py
```

测试覆盖：尺寸调整、水平翻转、完成回传 `status=ok`、取消回传 `status=cancelled` 且不产生输出文件、Pascal 宿主读取 meta 并刷新预览。