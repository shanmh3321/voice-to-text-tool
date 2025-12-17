@echo off
echo 正在安装语音转文本工具...
echo 请确保您有管理员权限

REM 创建程序目录
if not exist "%PROGRAMFILES%\语音转文本工具" mkdir "%PROGRAMFILES%\语音转文本工具"

REM 复制文件
xcopy /E /Y /I "dist\语音转文本工具" "%PROGRAMFILES%\语音转文本工具\"

REM 创建桌面快捷方式
powershell -Command "$WshShell = New-Object -comObject WScript.Shell; $Shortcut = $WshShell.CreateShortcut('%USERPROFILE%\Desktop\语音转文本工具.lnk'); $Shortcut.TargetPath = '%PROGRAMFILES%\语音转文本工具\语音转文本工具.exe'; $Shortcut.Save()"

echo 安装完成！
echo 您可以在开始菜单或桌面找到快捷方式
echo 按任意键退出...
pause