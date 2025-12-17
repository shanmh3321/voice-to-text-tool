# 语音转文本工具 (Voice to Text Tool)

一个基于阿里云 DashScope API 的 Windows 语音转文本工具。支持实时录音、一键转换、自动粘贴，并提供现代化的悬浮窗界面。

![界面预览](assets/screenshot.png)
*(请在此处替换为实际的软件截图)*

## ✨ 功能特点

- **一键录音转换**：按住热键（默认右 Alt）说话，松开即转文字。
- **自动粘贴**：转换后的文字自动输入到当前光标位置。
- **现代化界面**：美观的悬浮窗显示录音状态和转换结果。
- **首次配置向导**：简单的引导流程，轻松配置 API 密钥。
- **高度可配置**：支持自定义热键、提示音、界面风格等。
- **系统托盘集成**：后台静默运行，随时待命。

## 🛠️ 技术栈

- **Python 3.10+**
- **GUI**: Tkinter (配置向导), PySide6/PyQt (部分组件), pystray (系统托盘)
- **Audio**: sounddevice, numpy
- **API**: 阿里云 DashScope (通义千问语音识别)
- **System**: pywin32, keyboard

## 📦 安装与使用

### 方式一：下载安装包（推荐）

请在 [Releases](releases) 页面下载最新版本的安装包。

1. 解压 ZIP 包。
2. 运行 `启动应用.bat`。
3. 首次运行根据提示输入 API 密钥。

### 方式二：源码运行

1. 克隆仓库：
   ```bash
   git clone https://github.com/your-username/voice-to-text-tool.git
   cd voice-to-text-tool
   ```

2. 安装依赖：
   ```bash
   pip install -r requirements.txt
   ```

3. 运行程序：
   ```bash
   python voice_to_text_real_api.py
   ```

## ⚙️ 配置说明

配置文件位于程序运行目录下的 `config.json`。首次运行会自动生成，也可以手动复制 `config.example.json` 进行修改。

主要配置项：
- `api_key`: 阿里云 DashScope API 密钥
- `hotkey`: 录音热键 (默认 "right alt")
- `language`: 识别语言 (默认 "zh")

## 🔨 构建指南

如果需要自己打包生成 exe 文件：

1. 确保已安装所有依赖。
2. 运行构建脚本：
   ```bash
   python build_installer.py
   ```
3. 构建完成后，安装包将生成在 `SpeechToText_Installer` 目录下。

## 📄 许可证

[MIT License](LICENSE)
*(请确认您选择的许可证)*

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！
