# Z-PicEditor Pascal/Lazarus 宿主桥接

`ZPicEditorHost.pas` 是 Z-PicEditor 的 Pascal 宿主集成单元（FPC/Lazarus，Linux/macOS/Windows 通用），按 ImageEditorPool 统一返回协议拉起 `host/z-picedit-host`。

## 接口

```pascal
uses ZPicEditorHost;

function FindZPicEditorHost(const AExtraDir: string = ''): string;
function EditImageWithZPicEditor(const ASourceFile, AOutputFile: string;
  const AHostExecutable: string = ''): TZPicEditorResult;
function ParseZPicEditorMeta(const AMetaFile: string): TZPicEditorResult;
```

`TZPicEditorResult`：`Success / Cancelled / Status / OutputFile / SourceFile / Format / Message / Width / Height / Bytes / MetaFile`。

## 用法

```pascal
uses ZPicEditorHost;

var
  R: TZPicEditorResult;
begin
  R := EditImageWithZPicEditor('input.png', '/tmp/output.png');
  if R.Success then
    // 宿主刷新为 R.OutputFile（R.Width × R.Height，R.Format）
  else if R.Cancelled then
    // 用户取消，宿主保留原图
  else
    // R.Message 给出失败原因
end;
```

## 与 ImageEditorPool 配合

`ImageEditorPool/src/ImageEditorPool.pas` 已登记 `z-picedit` 候选项（`iekWeb`），可直接：

```pascal
R := FPool.EditImage('z-picedit', SourceFile, OutputFile);
```

或通过环境变量 `Z_PICEDIT_HOST` 指定 `host/z-picedit-host` 路径。完整协议、桥接流程与验证截图见 `docs/host-integration.md`。