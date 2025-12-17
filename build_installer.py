"""
自动化构建脚本
用于打包语音转文本应用为Windows可执行文件
"""
import os
import sys
import shutil
import subprocess
from pathlib import Path


class BuildScript:
    def __init__(self):
        self.project_dir = Path(__file__).parent
        self.dist_dir = self.project_dir / "dist"
        self.build_dir = self.project_dir / "build"
        self.output_dir = self.project_dir / "SpeechToText_Installer"
        
    def clean_previous_builds(self):
        """清理之前的构建文件"""
        print("🧹 清理之前的构建文件...")
        
        dirs_to_clean = [self.dist_dir, self.build_dir, self.output_dir]
        for dir_path in dirs_to_clean:
            if dir_path.exists():
                shutil.rmtree(dir_path)
                print(f"   已删除: {dir_path}")
        
    def check_dependencies(self):
        """检查依赖是否已安装"""
        print("📦 检查依赖...")
        
        try:
            import PyInstaller
            print("   ✓ PyInstaller 已安装")
        except ImportError:
            print("   ✗ PyInstaller 未安装")
            print("   正在安装 PyInstaller...")
            subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])
            
    def create_spec_file(self):
        """创建 PyInstaller spec 文件"""
        print("📝 创建 PyInstaller 配置文件...")
        
        spec_content = '''# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller 配置文件
用于打包语音转文本应用为独立可执行文件
"""

block_cipher = None

# 需要包含的数据文件
added_files = [
    ('settings.html', '.'),
    ('config.example.json', '.'),
]

# 检查sounds目录是否存在
import os
if os.path.exists('sounds'):
    added_files.append(('sounds', 'sounds'))

# 需要包含的隐藏导入
hiddenimports = [
    'sounddevice',
    'wave',
    'keyboard',
    'pyperclip',
    'requests',
    'pystray',
    'PIL',
    'PIL.Image',
    'pyautogui',
    'numpy',
    'dashscope',
    'win32con',
    'win32api',
    'win32gui',
    'plyer',
    'plyer.platforms.win.notification',
    'statistics_manager',
    'settings_server',
    'config_manager',
    'enhanced_sound_player',
    'modern_floating_widget',
    'overlay_window',
    'wpf_overlay_wrapper',
    'add_edit_mode',
    'disable_keys_when_not_editing',
    'first_run_wizard',
]

a = Analysis(
    ['voice_to_text_real_api.py'],
    pathex=[],
    binaries=[],
    datas=added_files,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='语音转文本',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,  # 不显示控制台窗口
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,  # 可以添加图标文件路径
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='语音转文本',
)
'''
        
        spec_file = self.project_dir / "voice_to_text_temp.spec"
        with open(spec_file, 'w', encoding='utf-8') as f:
            f.write(spec_content)
        
        print(f"   已创建: {spec_file}")
        return spec_file
        
    def build_executable(self, spec_file):
        """使用 PyInstaller 构建可执行文件"""
        print("🔨 开始构建可执行文件...")
        print("   这可能需要几分钟时间，请耐心等待...")
        
        try:
            # 使用 Python 模块方式调用 PyInstaller，避免中文路径问题
            subprocess.check_call([
                sys.executable,
                "-m",
                "PyInstaller",
                "--clean",
                str(spec_file)
            ])
            print("   ✓ 构建成功！")
            return True
        except subprocess.CalledProcessError as e:
            print(f"   ✗ 构建失败: {e}")
            return False
            
    def create_installer_package(self):
        """创建安装包目录"""
        print("📦 创建安装包...")
        
        # 创建输出目录
        self.output_dir.mkdir(exist_ok=True)
        
        # 复制可执行文件目录
        exe_source = self.dist_dir / "语音转文本"
        exe_dest = self.output_dir / "语音转文本"
        
        if exe_source.exists():
            shutil.copytree(exe_source, exe_dest)
            print(f"   已复制可执行文件到: {exe_dest}")
        else:
            print(f"   ✗ 找不到可执行文件: {exe_source}")
            return False
        
        # 复制配置示例文件
        config_example = self.project_dir / "config.example.json"
        if config_example.exists():
            shutil.copy(config_example, exe_dest / "config.example.json")
            print("   已复制配置示例文件")
        
        # 创建启动脚本
        self.create_launcher_script(exe_dest)
        
        # 创建使用说明
        self.create_readme(self.output_dir)
        
        print(f"\n✅ 安装包创建完成！")
        print(f"   位置: {self.output_dir}")
        
        return True
        
    def create_launcher_script(self, exe_dir):
        """创建启动脚本"""
        launcher_content = '''@echo off
chcp 65001 >nul
title 语音转文本工具

echo ========================================
echo       语音转文本工具
echo ========================================
echo.

REM 检查配置文件是否存在
if not exist "config.json" (
    echo 首次运行，启动配置向导...
    echo.
    
    REM 运行首次配置向导
    start /wait "" "语音转文本.exe" --first-run
    
    if not exist "config.json" (
        echo.
        echo 配置未完成。
        echo 您可以手动复制 config.example.json 为 config.json 并编辑。
        echo.
        pause
        exit /b 1
    )
)

echo 正在启动应用...
echo.
echo 提示：
echo - 按住热键说话即可将语音转换为文字
echo - 右键点击系统托盘图标可以打开设置
echo - 最小化到系统托盘后台运行
echo.

start "" "语音转文本.exe"

REM 等待2秒后自动关闭此窗口
timeout /t 2 /nobreak >nul
exit
'''
        
        launcher_file = exe_dir / "启动应用.bat"
        with open(launcher_file, 'w', encoding='utf-8') as f:
            f.write(launcher_content)
        
        print("   已创建启动脚本")
        
    def create_readme(self, output_dir):
        """创建使用说明"""
        readme_content = '''# 语音转文本工具 - 使用说明

## 安装步骤

1. 将整个文件夹复制到您想要的位置（例如：C:\\Program Files\\语音转文本）
2. 双击运行 "语音转文本\\启动应用.bat"
3. 首次运行会弹出配置向导，请按照提示配置API密钥

## 获取API密钥

1. 访问阿里云DashScope控制台：https://dashscope.console.aliyun.com/apiKey
2. 登录您的阿里云账号
3. 创建或复制您的API密钥
4. 在配置向导中粘贴API密钥

## 使用方法

1. 启动应用后，程序会最小化到系统托盘（右下角）
2. 按住热键（默认：右Alt键）开始录音
3. 说话
4. 松开热键停止录音
5. 语音会自动转换为文字并粘贴到当前光标位置

## 设置

- 右键点击系统托盘图标
- 选择"打开设置"
- 可以修改热键、语言等配置

## 热键选项

- 右Alt / 左Alt
- 右Ctrl / 左Ctrl
- F1 / F2
- 组合键（如：左Ctrl+左Alt）

## 常见问题

### Q: 无法录音？
A: 请检查麦克风权限，确保Windows允许应用访问麦克风

### Q: 转换失败？
A: 请检查：
   1. API密钥是否正确
   2. 网络连接是否正常
   3. 是否有足够的API调用额度

### Q: 如何卸载？
A: 直接删除整个文件夹即可

## 技术支持

如有问题，请检查：
1. config.json 配置文件是否正确
2. 网络连接是否正常
3. API密钥是否有效

## 版本信息

版本：1.0.0
构建日期：2025-12-17
'''
        
        readme_file = output_dir / "使用说明.txt"
        with open(readme_file, 'w', encoding='utf-8') as f:
            f.write(readme_content)
        
        print("   已创建使用说明")
        
    def run(self):
        """执行完整的构建流程"""
        print("=" * 60)
        print("  语音转文本应用 - 自动化构建脚本")
        print("=" * 60)
        print()
        
        try:
            # 1. 清理之前的构建
            self.clean_previous_builds()
            print()
            
            # 2. 检查依赖
            self.check_dependencies()
            print()
            
            # 3. 创建spec文件
            spec_file = self.create_spec_file()
            print()
            
            # 4. 构建可执行文件
            if not self.build_executable(spec_file):
                print("\n❌ 构建失败！")
                return False
            print()
            
            # 5. 创建安装包
            if not self.create_installer_package():
                print("\n❌ 创建安装包失败！")
                return False
            
            # 6. 清理临时文件
            if spec_file.exists():
                spec_file.unlink()
            
            print("\n" + "=" * 60)
            print("  🎉 构建完成！")
            print("=" * 60)
            print(f"\n安装包位置: {self.output_dir.absolute()}")
            print("\n下一步：")
            print("1. 将 SpeechToText_Installer 文件夹分发给用户")
            print("2. 用户运行 '语音转文本\\启动应用.bat' 即可使用")
            print()
            
            return True
            
        except Exception as e:
            print(f"\n❌ 构建过程出错: {e}")
            import traceback
            traceback.print_exc()
            return False


if __name__ == "__main__":
    builder = BuildScript()
    success = builder.run()
    
    if not success:
        sys.exit(1)
