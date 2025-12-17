; Inno Setup 安装脚本
; 用于创建专业的 Windows 安装程序

#define MyAppName "语音转文本工具"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Your Name"
#define MyAppURL "https://your-website.com"
#define MyAppExeName "语音转文本.exe"

[Setup]
; 应用基本信息
AppId={{YOUR-GUID-HERE}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}

; 安装路径
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes

; 输出设置
OutputDir=installer_output
OutputBaseFilename=语音转文本工具_v{#MyAppVersion}_安装程序
SetupIconFile=icon.ico
Compression=lzma2
SolidCompression=yes

; Windows 版本要求
MinVersion=10.0
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64

; 权限
PrivilegesRequired=admin

; 界面
WizardStyle=modern
DisableWelcomePage=no

[Languages]
Name: "chinesesimplified"; MessagesFile: "compiler:Languages\ChineseSimplified.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "quicklaunchicon"; Description: "创建快速启动栏图标"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; 主程序文件
Source: "SpeechToText_Installer\语音转文本\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
; 使用说明
Source: "SpeechToText_Installer\使用说明.txt"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
; 开始菜单图标
Name: "{group}\{#MyAppName}"; Filename: "{app}\启动应用.bat"; WorkingDir: "{app}"
Name: "{group}\使用说明"; Filename: "{app}\使用说明.txt"
Name: "{group}\打开设置"; Filename: "{app}\{#MyAppExeName}"; Parameters: "--settings"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"

; 桌面图标
Name: "{commondesktop}\{#MyAppName}"; Filename: "{app}\启动应用.bat"; WorkingDir: "{app}"; Tasks: desktopicon

; 快速启动栏图标
Name: "{userappdata}\Microsoft\Internet Explorer\Quick Launch\{#MyAppName}"; Filename: "{app}\启动应用.bat"; WorkingDir: "{app}"; Tasks: quicklaunchicon

[Run]
; 安装完成后运行
Filename: "{app}\启动应用.bat"; Description: "立即启动 {#MyAppName}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; 卸载时删除配置文件（可选）
Type: files; Name: "{app}\config.json"
Type: files; Name: "{app}\statistics.json"
Type: dirifempty; Name: "{app}"

[Code]
// 检查是否已安装
function InitializeSetup(): Boolean;
var
  ResultCode: Integer;
begin
  Result := True;
  
  // 检查是否已安装旧版本
  if RegKeyExists(HKEY_LOCAL_MACHINE, 'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\{#MyAppName}_is1') then
  begin
    if MsgBox('检测到已安装旧版本，是否卸载后继续安装？', mbConfirmation, MB_YESNO) = IDYES then
    begin
      // 这里可以添加卸载旧版本的代码
      Result := True;
    end
    else
    begin
      Result := False;
    end;
  end;
end;

// 安装完成后的提示
procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
  begin
    // 可以在这里添加首次运行的初始化代码
  end;
end;

[Messages]
; 自定义消息
WelcomeLabel1=欢迎使用 [name] 安装向导
WelcomeLabel2=这将在您的计算机上安装 [name/ver]。%n%n本工具可以将语音实时转换为文字，支持多种热键配置。%n%n首次使用需要配置阿里云 DashScope API 密钥。
FinishedHeadingLabel=完成 [name] 安装向导
FinishedLabel=安装程序已在您的计算机上安装了 [name]。%n%n首次运行时会弹出配置向导，请按照提示配置 API 密钥。
