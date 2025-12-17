# 语音转文本工具 - 打包说明

## 概述

本文档说明如何将语音转文本应用打包为Windows独立安装包。

## 前置要求

### 开发环境
- Python 3.8 或更高版本
- Windows 10/11 操作系统

### 依赖包
所有依赖已列在 `requirements.txt` 文件中。

## 快速开始

### 方法一：使用自动化构建脚本（推荐）

1. **安装依赖**
   ```bash
   pip install -r requirements.txt
   ```

2. **运行构建脚本**
   ```bash
   python build_installer.py
   ```

3. **等待构建完成**
   - 脚本会自动完成所有构建步骤
   - 构建时间约 3-5 分钟

4. **获取安装包**
   - 构建完成后，在 `SpeechToText_Installer` 目录中找到安装包
   - 整个文件夹即为可分发的安装包

### 方法二：手动构建

1. **安装 PyInstaller**
   ```bash
   pip install pyinstaller
   ```

2. **创建 spec 文件**
   - 参考 `build_installer.py` 中的 spec 文件内容
   - 或使用以下命令生成基础 spec 文件：
   ```bash
   pyi-makespec --noconsole --onedir voice_to_text_real_api.py
   ```

3. **编辑 spec 文件**
   - 添加所有需要的隐藏导入
   - 添加数据文件（settings.html, sounds等）

4. **运行 PyInstaller**
   ```bash
   pyinstaller --clean voice_to_text_temp.spec
   ```

5. **复制必要文件**
   - 将 `dist/语音转文本` 目录复制到安装包目录
   - 添加 `config.example.json`
   - 创建启动脚本

## 构建输出

构建完成后，`SpeechToText_Installer` 目录结构如下：

```
SpeechToText_Installer/
├── 语音转文本/
│   ├── 语音转文本.exe          # 主程序
│   ├── settings.html          # 设置页面
│   ├── config.example.json    # 配置示例
│   ├── sounds/                # 音效文件（如果有）
│   ├── 启动应用.bat            # 启动脚本
│   └── [其他依赖文件]
└── 使用说明.txt               # 用户手册
```

## 分发安装包

### 方式一：ZIP 压缩包
1. 将 `SpeechToText_Installer` 目录压缩为 ZIP 文件
2. 分发 ZIP 文件给用户
3. 用户解压后运行 `语音转文本\启动应用.bat`

### 方式二：Inno Setup 安装程序（可选）

如果需要创建专业的 Windows 安装程序：

1. **安装 Inno Setup**
   - 下载：https://jrsoftware.org/isdl.php
   - 安装到系统

2. **创建安装脚本**
   - 使用 Inno Setup Script Wizard
   - 或参考下面的示例脚本

3. **示例 Inno Setup 脚本** (`installer.iss`)：

```iss
[Setup]
AppName=语音转文本工具
AppVersion=1.0.0
DefaultDirName={autopf}\语音转文本工具
DefaultGroupName=语音转文本工具
OutputDir=installer_output
OutputBaseFilename=语音转文本工具_安装程序
Compression=lzma2
SolidCompression=yes

[Files]
Source: "SpeechToText_Installer\语音转文本\*"; DestDir: "{app}"; Flags: recursesubdirs

[Icons]
Name: "{group}\语音转文本工具"; Filename: "{app}\启动应用.bat"
Name: "{group}\使用说明"; Filename: "{app}\..\使用说明.txt"
Name: "{commondesktop}\语音转文本工具"; Filename: "{app}\启动应用.bat"

[Run]
Filename: "{app}\启动应用.bat"; Description: "启动语音转文本工具"; Flags: postinstall nowait skipifsilent
```

4. **编译安装程序**
   - 在 Inno Setup 中打开 `installer.iss`
   - 点击 Build -> Compile
   - 生成的安装程序在 `installer_output` 目录

## 首次运行配置

用户首次运行应用时：

1. 双击 `启动应用.bat`
2. 自动弹出配置向导
3. 引导用户输入 API 密钥
4. 配置完成后自动启动应用

## 故障排除

### 问题：PyInstaller 构建失败

**解决方案：**
- 确保所有依赖已正确安装
- 检查 Python 版本（需要 3.8+）
- 尝试升级 PyInstaller：`pip install --upgrade pyinstaller`

### 问题：缺少 DLL 文件

**解决方案：**
- 安装 Visual C++ Redistributable
- 下载：https://aka.ms/vs/17/release/vc_redist.x64.exe

### 问题：打包后程序无法运行

**解决方案：**
1. 检查 spec 文件中的隐藏导入是否完整
2. 确保所有数据文件都已包含
3. 在 spec 文件中添加 `console=True` 查看错误信息

### 问题：音效文件缺失

**解决方案：**
- 确保 `sounds` 目录存在
- 在 spec 文件的 `datas` 中添加：`('sounds', 'sounds')`

## 测试清单

在分发前，请在干净的 Windows 系统上测试：

- [ ] 解压/安装成功
- [ ] 首次运行配置向导正常显示
- [ ] API 密钥配置成功保存
- [ ] 语音录音功能正常
- [ ] 语音转文字功能正常
- [ ] 系统托盘图标正常显示
- [ ] 设置页面可以正常打开
- [ ] 热键可以正常修改
- [ ] 卸载/删除干净

## 版本更新

更新应用版本时：

1. 修改代码
2. 更新版本号（在 `build_installer.py` 中）
3. 重新运行构建脚本
4. 测试新版本
5. 分发新的安装包

## 技术支持

如有构建问题，请检查：
1. Python 版本和依赖是否正确
2. PyInstaller 版本是否最新
3. Windows 系统是否有足够权限
4. 杀毒软件是否误报

## 附录：完整依赖列表

```
sounddevice>=0.4.6
numpy>=1.24.0
keyboard>=0.13.5
pyperclip>=1.8.2
pyautogui>=0.9.54
pystray>=0.19.5
Pillow>=10.0.0
pywin32>=306
plyer>=2.1.0
requests>=2.31.0
dashscope>=1.14.0
pyinstaller>=6.0.0
```

## 许可证

请根据您的项目需求添加适当的许可证信息。
