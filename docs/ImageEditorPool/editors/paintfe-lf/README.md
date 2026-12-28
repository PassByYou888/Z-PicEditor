# PaintFE-LF 宿主返回改造（Linux / Rust）

本目录记录把开源图片编辑器 **PaintFE** 改造成宿主内置图片编辑器的补丁与验证方式。

## 上游基线

- 仓库：`https://github.com/kylejckson/PaintFE.git`
- 提交：`fcd8fe7`
- 许可：MIT
- Linux 源码工作目录：`/home/user/lfwork/PaintFE/src`

## 改造内容

1. **宿主协议参数**：支持 `--return-output <file>`、`--return-meta <file>` 等参数，启用宿主返回模式。
2. **统一返回 UI**：宿主模式下顶部工具栏并排显示「完成并返回」「取消并返回」按钮；支持 `Ctrl+Enter` 完成返回、`Esc` 或按钮取消。
3. **统一返回协议**：写 JSON meta（`status=ok` 或 `status=cancelled`，取消不生成输出图片）。
4. **真实编辑导出修复**：`src/io.rs` 的 `prepare_export_image` 在存在实时工具预览（如刚画完的画笔笔迹）时跳过 deep-pixel 快速路径，改为带预览的 `composite()`，确保「完成并返回」不会丢失用户最新笔迹。
5. **宿主窗口标题**：宿主模式下窗口标题显示 `PaintFE-LF · 宿主编辑模式 - <项目名>`。
6. **FPC/GTK 链接环境**：Linux 构建需要 `LIBRARY_PATH=/home/user/lazlibs` 提供 GTK3 等共享库链接路径。

补丁文件：`patches/paintfe-lf-host-return.patch`（相对上游提交 `fcd8fe7`）。

## 编译

```bash
cd /home/user/lfwork/PaintFE/src
PATH=/home/user/.cargo/bin:$PATH LIBRARY_PATH=/home/user/lazlibs cargo build --release
cp target/release/PaintFE \
  /home/user/Doubao/chats/38462355501001218/ImageEditorPool/third_party/paintfe-lf/paintfe-lf
```

产物：`third_party/paintfe-lf/paintfe-lf`

## 实测结论

- 宿主下拉切换 `paintfe-lf` → 打开原生 GUI → 按 `B` 选画笔并真实绘制 → 点击「完成并返回」：输出 960×640，与源图差异 2,378 像素，宿主刷新预览。
- 再次打开 → 绘制 → 点击「取消并返回」：`status=cancelled`，不生成输出图片。
- 自动化回归见 `tests/test_pool_editors_e2e.py`。
