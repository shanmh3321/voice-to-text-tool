import clr
import threading
import time
import queue
import os
import sys
from pathlib import Path

# 添加当前目录到Python路径
current_dir = Path(__file__).parent
sys.path.append(str(current_dir))

# 加载WPF相关程序集
try:
    clr.AddReference('PresentationFramework')
    clr.AddReference('PresentationCore')
    clr.AddReference('WindowsBase')
    clr.AddReference('System.ComponentModel')
    print("[WPF] 成功加载WPF程序集")
except Exception as e:
    print(f"[WPF] 加载WPF程序集失败: {e}")

# 编译和加载C#代码
import pythonnet
from pythonnet import load

class WPFOverlayWrapper:
    """WPF悬浮窗口Python包装器"""

    def __init__(self):
        self.overlay_manager = None
        self.ui_thread = None
        self.command_queue = queue.Queue()
        self.running = True
        self.is_initialized = False
        self.initialization_timeout = 10.0

        print("[WPF] 初始化WPF悬浮窗口包装器...")

    def _compile_csharp_code(self):
        """编译C#代码"""
        try:
            # 检查是否存在预编译的DLL
            dll_path = current_dir / "VoiceToTextOverlay.dll"
            if dll_path.exists():
                print(f"[WPF] 发现预编译DLL: {dll_path}")
                clr.AddReference(str(dll_path))
                return True

            # 如果不存在，尝试动态编译
            csharp_code_path = current_dir / "ModernOverlay.xaml.cs"
            if not csharp_code_path.exists():
                print(f"[WPF] C#代码文件不存在: {csharp_code_path}")
                return False

            print("[WPF] 正在动态编译C#代码...")

            # 读取C#代码
            with open(csharp_code_path, 'r', encoding='utf-8') as f:
                csharp_code = f.read()

            # 动态编译C#代码
            import subprocess
            import tempfile

            # 创建临时编译目录
            with tempfile.TemporaryDirectory() as temp_dir:
                temp_dll_path = os.path.join(temp_dir, "VoiceToTextOverlay.dll")

                # 构建编译命令
                compile_cmd = [
                    "csc.exe",  # C#编译器
                    "/target:library",
                    f"/out:{temp_dll_path}",
                    "/reference:PresentationFramework.dll",
                    "/reference:PresentationCore.dll",
                    "/reference:WindowsBase.dll",
                    "/reference:System.ComponentModel.dll",
                    "/reference:System.Xaml.dll",
                    "/reference:WindowsFormsIntegration.dll",
                    str(csharp_code_path)
                ]

                try:
                    result = subprocess.run(compile_cmd, capture_output=True, text=True)
                    if result.returncode == 0:
                        print("[WPF] C#代码编译成功")

                        # 复制编译后的DLL到当前目录
                        import shutil
                        shutil.copy2(temp_dll_path, str(dll_path))

                        # 加载编译后的DLL
                        clr.AddReference(str(dll_path))
                        return True
                    else:
                        print(f"[WPF] C#代码编译失败: {result.stderr}")
                        return False

                except FileNotFoundError:
                    print("[WPF] 未找到csc.exe编译器，尝试使用.NET CLI...")
                    return self._compile_with_dotnet_cli(csharp_code_path, temp_dll_path)

        except Exception as e:
            print(f"[WPF] 编译C#代码时出错: {e}")
            import traceback
            traceback.print_exc()
            return False

    def _compile_with_dotnet_cli(self, csharp_file, output_path):
        """使用.NET CLI编译C#代码"""
        try:
            # 创建项目文件
            project_content = '''<Project Sdk="Microsoft.NET.Sdk.WindowsDesktop">
  <PropertyGroup>
    <TargetFramework>net6.0-windows</TargetFramework>
    <UseWPF>true</UseWPF>
    <OutputType>library</OutputType>
    <AssemblyName>VoiceToTextOverlay</AssemblyName>
  </PropertyGroup>
</Project>'''

            project_dir = Path(output_path).parent / "temp_project"
            project_dir.mkdir(exist_ok=True)

            project_file = project_dir / "VoiceToTextOverlay.csproj"
            with open(project_file, 'w') as f:
                f.write(project_content)

            # 复制C#文件
            cs_file = project_dir / "ModernOverlay.cs"
            with open(csharp_file, 'r', encoding='utf-8') as src:
                content = src.read()

            # 移除XAML引用，只保留纯C#代码
            content = content.replace("InitializeComponent();", "// InitializeComponent() - XAML not used in this version")

            with open(cs_file, 'w', encoding='utf-8') as dst:
                dst.write(content)

            # 编译项目
            compile_cmd = ["dotnet", "build", str(project_file), "--configuration", "Release", "--output", str(project_dir / "bin")]
            result = subprocess.run(compile_cmd, capture_output=True, text=True)

            if result.returncode == 0:
                print("[WPF] 使用.NET CLI编译成功")

                # 找到编译后的DLL
                dll_files = list((project_dir / "bin").glob("*.dll"))
                if dll_files:
                    import shutil
                    shutil.copy2(str(dll_files[0]), str(Path(output_path).parent / "VoiceToTextOverlay.dll"))
                    clr.AddReference(str(dll_files[0]))
                    return True
            else:
                print(f"[WPF] .NET CLI编译失败: {result.stderr}")

        except Exception as e:
            print(f"[WPF] 使用.NET CLI编译时出错: {e}")

        return False

    def _ui_thread_func(self):
        """UI线程函数"""
        try:
            # 编译C#代码
            if not self._compile_csharp_code():
                print("[WPF] 无法编译C#代码，使用简化版本")
                self._use_simplified_version()
                return

            # 导入命名空间
            from VoiceToText import ModernOverlayManager

            # 创建管理器
            self.overlay_manager = ModernOverlayManager()

            # 显示窗口
            self.overlay_manager.ShowOverlay()

            self.is_initialized = True
            print("[WPF] 悬浮窗口初始化完成")

            # 启动命令处理
            self._process_commands()

        except Exception as e:
            print(f"[WPF] UI线程错误: {e}")
            import traceback
            traceback.print_exc()
            self._use_simplified_version()

    def _use_simplified_version(self):
        """使用简化版本（纯Python实现）"""
        print("[WPF] 使用简化版本")
        try:
            # 创建简化版的WPF窗口
            from System.Windows import Application, Window, WindowStyle, ResizeMode
            from System.Windows.Controls import Grid, Border, TextBlock
            from System.Windows.Media import Brushes, SolidColorBrush, Color
            from System.Windows import HorizontalAlignment, VerticalAlignment, FontWeights
            from System.Windows import Thickness, CornerRadius

            class SimpleOverlay(Window):
                def __init__(self):
                    self.WindowStyle = getattr(WindowStyle, 'None')
                    self.AllowsTransparency = True
                    self.Background = Brushes.Transparent
                    self.Topmost = True
                    self.ResizeMode = getattr(ResizeMode, 'NoResize')
                    self.ShowInTaskbar = False
                    self.Title = "语音转文本"
                    self.Width = 60  # 待机状态宽度
                    self.Height = 10  # 待机状态高度
                    self.Left = 100
                    self.Top = 100

                    # 创建UI
                    self.setup_ui()
                    self.is_recording = False

                def setup_ui(self):
                    # 主Grid
                    main_grid = Grid()
                    main_grid.Margin = Thickness(0)  # 移除边距

                    # Border - 待机状态样式
                    self.border = Border()
                    self.border.CornerRadius = CornerRadius(5)  # 小圆角
                    self.border.Background = SolidColorBrush(Color.FromArgb(128, 0, 0, 0))  # 半透明黑色
                    self.border.BorderBrush = SolidColorBrush(Color.FromArgb(255, 255, 255, 255))  # 白色边框
                    self.border.BorderThickness = Thickness(2)  # 2px边框

                    # TextBlock
                    self.text_block = TextBlock()
                    self.text_block.Text = "点击开始录音"
                    self.text_block.Foreground = Brushes.White
                    self.text_block.FontSize = 14
                    self.text_block.FontWeight = FontWeights.Bold
                    self.text_block.HorizontalAlignment = HorizontalAlignment.Center
                    self.text_block.VerticalAlignment = VerticalAlignment.Center
                    self.text_block.Margin = Thickness(15, 8, 15, 8)

                    self.border.Child = self.text_block
                    main_grid.Children.Add(self.border)
                    self.Content = main_grid

                def SetRecordingState(self, recording):
                    self.is_recording = recording
                    if recording:
                        self.text_block.Text = "正在录音..."
                        self.border.Background = SolidColorBrush(Color.FromArgb(200, 255, 68, 68))  # 半透明红色
                        self.border.CornerRadius = CornerRadius(20)  # 大圆角
                        self.border.BorderThickness = Thickness(2)  # 2px边框
                        self.Width = 90  # 录音状态宽度
                        self.Height = 40  # 录音状态高度
                        # 调整字体大小
                        self.text_block.FontSize = 12
                        self.text_block.Margin = Thickness(10, 8, 10, 8)  # 调整边距
                    else:
                        self.text_block.Text = "点击开始录音"
                        self.border.Background = SolidColorBrush(Color.FromArgb(128, 0, 0, 0))  # 半透明黑色
                        self.border.CornerRadius = CornerRadius(5)  # 小圆角
                        self.border.BorderThickness = Thickness(2)  # 2px边框
                        self.Width = 60  # 待机状态宽度
                        self.Height = 10  # 待机状态高度
                        # 调整字体大小
                        self.text_block.FontSize = 8
                        self.text_block.Margin = Thickness(5, 2, 5, 2)  # 小边距

            # 创建应用和窗口
            app = Application()
            overlay = SimpleOverlay()

            self.overlay_manager = overlay
            self.is_initialized = True

            # 显示窗口
            overlay.Show()

            # 运行应用
            app.Run(overlay)

        except Exception as e:
            print(f"[WPF] 简化版本也失败了: {e}")

    def _process_commands(self):
        """处理命令队列"""
        try:
            while self.running:
                try:
                    command = self.command_queue.get(timeout=0.1)
                    if command['type'] == 'set_recording':
                        self._set_recording_safe(command['value'])
                    elif command['type'] == 'close':
                        break
                except queue.Empty:
                    continue
                except Exception as e:
                    print(f"[WPF] 命令处理错误: {e}")

        except Exception as e:
            print(f"[WPF] 命令处理循环错误: {e}")

    def _set_recording_safe(self, recording):
        """安全设置录音状态"""
        try:
            if self.overlay_manager:
                if hasattr(self.overlay_manager, 'SetRecordingState'):
                    self.overlay_manager.SetRecordingState(recording)
                else:
                    # 简化版本
                    self.overlay_manager.SetRecordingState(recording)
        except Exception as e:
            print(f"[WPF] 设置录音状态失败: {e}")

    def set_recording(self, recording):
        """设置录音状态（线程安全）"""
        self.command_queue.put({'type': 'set_recording', 'value': recording})

    def start(self):
        """启动悬浮窗口"""
        if not self.is_initialized:
            self.ui_thread = threading.Thread(target=self._ui_thread_func, daemon=True)
            self.ui_thread.start()

            # 等待初始化完成
            timeout = self.initialization_timeout
            start_time = time.time()
            while not self.is_initialized and time.time() - start_time < timeout:
                time.sleep(0.1)

            if self.is_initialized:
                print("[WPF] 悬浮窗口启动完成")
            else:
                print("[WPF] 悬浮窗口启动超时")

    def close(self):
        """关闭悬浮窗口"""
        self.running = False
        self.command_queue.put({'type': 'close'})

        if self.overlay_manager:
            try:
                if hasattr(self.overlay_manager, 'Dispose'):
                    self.overlay_manager.Dispose()
                elif hasattr(self.overlay_manager, 'CloseWindow'):
                    self.overlay_manager.CloseWindow()
                elif hasattr(self.overlay_manager, 'Close'):
                    self.overlay_manager.Close()
            except Exception as e:
                print(f"[WPF] 关闭窗口时出错: {e}")

# 全局实例
wpf_overlay_wrapper = None

def create_wpf_overlay():
    """创建WPF悬浮窗口"""
    global wpf_overlay_wrapper
    if wpf_overlay_wrapper is None:
        wpf_overlay_wrapper = WPFOverlayWrapper()
        wpf_overlay_wrapper.start()
    return wpf_overlay_wrapper

def get_wpf_overlay():
    """获取WPF悬浮窗口实例"""
    return wpf_overlay_wrapper