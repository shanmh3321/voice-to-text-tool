@echo off
chcp 65001 >nul
title 创建发布包

echo ========================================
echo       正在创建发布包...
echo ========================================
echo.

set "SOURCE_DIR=SpeechToText_Installer"
set "ZIP_NAME=语音转文本工具_v1.0.0.zip"

if not exist "%SOURCE_DIR%" (
    echo 错误：找不到 %SOURCE_DIR% 文件夹
    echo 请先运行 build_installer.py
    pause
    exit /b 1
)

if exist "%ZIP_NAME%" (
    echo 删除旧的压缩包...
    del "%ZIP_NAME%"
)

echo 正在压缩文件夹...
powershell -Command "Compress-Archive -Path '%SOURCE_DIR%' -DestinationPath '%ZIP_NAME%'"

if exist "%ZIP_NAME%" (
    echo.
    echo ✅ 压缩完成！
    echo.
    echo 请将以下文件发送给用户：
    echo ----------------------------------------
    echo %CD%\%ZIP_NAME%
    echo ----------------------------------------
    echo.
) else (
    echo ❌ 压缩失败
)

pause
