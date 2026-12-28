unit ZPicEditorHost;

{ Z-PicEditor -> Pascal/Lazarus 宿主桥接单元（Linux/macOS/Windows 通用）

  通过统一返回协议拉起本地 Z-PicEditor 宿主桥：
    <z-picedit-host> <source> --return-output <out> --return-meta <meta.json>
  编辑器窗口内点击「完成并返回」后输出文件与 meta 落盘；
  点击「取消并返回」时 meta.status=cancelled，不产生输出文件。
  宿主只需读取 TZPicEditorResult 并刷新自己的图片预览控件。 }

{$mode objfpc}{$H+}

interface

uses
  Classes, SysUtils, Process, fpjson, jsonparser;

type
  TZPicEditorResult = record
    Success: Boolean;
    Cancelled: Boolean;
    Status: string;
    OutputFile: string;
    SourceFile: string;
    Format: string;
    Message: string;
    Width: Int64;
    Height: Int64;
    Bytes: Int64;
    MetaFile: string;
  end;

{ 按环境变量 Z_PICEDIT_HOST / Z_PICEDIT_BIN、PATH、宿主程序相对目录的顺序查找桥接脚本。 }
function FindZPicEditorHost(const AExtraDir: string = ''): string;

{ 以统一协议运行 Z-PicEditor 并等待用户完成/取消。 }
function EditImageWithZPicEditor(const ASourceFile, AOutputFile: string;
  const AHostExecutable: string = ''): TZPicEditorResult;

{ 解析 host bridge 写出的 meta JSON。 }
function ParseZPicEditorMeta(const AMetaFile: string): TZPicEditorResult;

implementation

function NewResult: TZPicEditorResult;
begin
  Result := Default(TZPicEditorResult);
  Result.Status := 'error';
end;

function JsonString(AData: TJSONData; const AName: string; const ADefault: string = ''): string;
var
  Node: TJSONData;
begin
  Result := ADefault;
  if AData is TJSONObject then
  begin
    Node := TJSONObject(AData).Find(AName);
    if (Node <> nil) and (Node.JSONType <> jtNull) then
      Result := Node.AsString;
  end;
end;

function JsonInt64(AData: TJSONData; const AName: string): Int64;
var
  Node: TJSONData;
begin
  Result := 0;
  if AData is TJSONObject then
  begin
    Node := TJSONObject(AData).Find(AName);
    if (Node <> nil) and (Node.JSONType = jtNumber) then
      Result := Node.AsInt64;
  end;
end;

function ParseZPicEditorMeta(const AMetaFile: string): TZPicEditorResult;
var
  Stream: TFileStream;
  Data: TJSONData;
begin
  Result := NewResult;
  Result.MetaFile := AMetaFile;
  if not FileExists(AMetaFile) then
  begin
    Result.Message := 'meta file not found: ' + AMetaFile;
    Exit;
  end;
  Stream := TFileStream.Create(AMetaFile, fmOpenRead or fmShareDenyNone);
  try
    try
      Data := GetJSON(Stream);
      try
        Result.Status := JsonString(Data, 'status', 'error');
        Result.OutputFile := JsonString(Data, 'output');
        Result.SourceFile := JsonString(Data, 'source');
        Result.Format := JsonString(Data, 'format');
        Result.Message := JsonString(Data, 'message');
        Result.Width := JsonInt64(Data, 'width');
        Result.Height := JsonInt64(Data, 'height');
        Result.Bytes := JsonInt64(Data, 'bytes');
        Result.Success := Result.Status = 'ok';
        Result.Cancelled := Result.Status = 'cancelled';
      finally
        Data.Free;
      end;
    except
      on E: Exception do
      begin
        Result.Status := 'error';
        Result.Message := 'invalid meta json: ' + E.Message;
      end;
    end;
  finally
    Stream.Free;
  end;
end;

function TryExistingFile(const APath: string): string;
begin
  Result := '';
  if (APath <> '') and FileExists(APath) then
    Result := ExpandFileName(APath);
end;

function FindZPicEditorHost(const AExtraDir: string): string;
var
  Env: string;
  BaseDir: string;

  function CheckDir(const ADir: string): string;
  begin
    Result := '';
    if ADir = '' then
      Exit;
    Result := TryExistingFile(IncludeTrailingPathDelimiter(ADir) + 'host' + PathDelim + 'z-picedit-host');
    if Result = '' then
      Result := TryExistingFile(IncludeTrailingPathDelimiter(ADir) + 'host' + PathDelim + 'z-picedit-host.sh');
  end;

begin
  Result := '';
  Env := GetEnvironmentVariable('Z_PICEDIT_HOST');
  if Env = '' then
    Env := GetEnvironmentVariable('Z_PICEDIT_BIN');
  Result := TryExistingFile(Env);
  if Result <> '' then
    Exit;

  Result := ExeSearch('z-picedit-host');
  if Result <> '' then
    Exit;

  if AExtraDir <> '' then
  begin
    Result := CheckDir(AExtraDir);
    if Result <> '' then
      Exit;
  end;

  BaseDir := ExtractFilePath(ExpandFileName(ParamStr(0)));
  Result := CheckDir(BaseDir);
  if Result <> '' then
    Exit;
  Result := CheckDir(ExpandFileName(BaseDir + '..'));
  if Result <> '' then
    Exit;
  Result := CheckDir(ExpandFileName(BaseDir + '..' + PathDelim + '..'));
  if Result <> '' then
    Exit;
  Result := CheckDir(ExpandFileName(BaseDir + '..' + PathDelim + '..' + PathDelim + 'Z-PicEditor'));
end;

function EditImageWithZPicEditor(const ASourceFile, AOutputFile: string;
  const AHostExecutable: string): TZPicEditorResult;
var
  HostExe, SourceAbs, OutputAbs, MetaFile: string;
  Proc: TProcess;
begin
  Result := NewResult;
  if not FileExists(ASourceFile) then
  begin
    Result.Message := 'source image not found: ' + ASourceFile;
    Exit;
  end;

  HostExe := AHostExecutable;
  if HostExe = '' then
    HostExe := FindZPicEditorHost;
  if (HostExe = '') or not FileExists(HostExe) then
  begin
    Result.Message := 'Z-PicEditor host bridge not found (set Z_PICEDIT_HOST or build Z-PicEditor)';
    Exit;
  end;

  SourceAbs := ExpandFileName(ASourceFile);
  OutputAbs := ExpandFileName(AOutputFile);
  MetaFile := OutputAbs + '.meta.json';
  if FileExists(MetaFile) then
    DeleteFile(MetaFile);
  if FileExists(OutputAbs) then
    DeleteFile(OutputAbs);

  Result.MetaFile := MetaFile;
  Proc := TProcess.Create(nil);
  try
    Proc.Executable := HostExe;
    Proc.CurrentDirectory := ExtractFilePath(ExpandFileName(HostExe));
    Proc.Parameters.Add(SourceAbs);
    Proc.Parameters.Add('--return-output');
    Proc.Parameters.Add(OutputAbs);
    Proc.Parameters.Add('--return-meta');
    Proc.Parameters.Add(MetaFile);
    Proc.Options := [poWaitOnExit];
    try
      Proc.Execute;
    except
      on E: Exception do
      begin
        Result.Message := 'failed to launch Z-PicEditor host bridge: ' + E.Message;
        Exit;
      end;
    end;
  finally
    Proc.Free;
  end;

  if not FileExists(MetaFile) then
  begin
    Result.Message := 'Z-PicEditor host bridge exited without meta file';
    Exit;
  end;
  Result := ParseZPicEditorMeta(MetaFile);
  if Result.Success and not FileExists(OutputAbs) then
  begin
    Result.Success := False;
    Result.Status := 'error';
    Result.Message := 'meta status ok but output file missing';
  end;
end;

end.