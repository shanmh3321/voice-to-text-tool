import clr
clr.AddReference('PresentationFramework')
clr.AddReference('PresentationCore')
clr.AddReference('WindowsBase')
clr.AddReference('System.ComponentModel')

import threading
import time
import queue
from System import Uri, TimeSpan, Environment
from System.Windows import Application, Window, WindowStyle, ResizeMode, SizeToContent, HorizontalAlignment, VerticalAlignment, TextWrapping, FontWeights, Thickness, CornerRadius
from System.Windows.Controls import Grid, Border, TextBlock
from System.Windows.Media import Brushes, SolidColorBrush, Color
from System.Windows.Threading import Dispatcher, DispatcherPriority
from System.ComponentModel import INotifyPropertyChanged, PropertyChangedEventArgs
from System.Windows.Media.Animation import DoubleAnimation, Storyboard
from System import PropertyChangedEventHandler

class OverlayViewModel(INotifyPropertyChanged):
    """MVVM ViewModel for the overlay window"""

    def __init__(self):
        self._is_recording = False
        self._status_text = "点击开始录音"
        self._background_color = Color.FromArgb(128, 0, 0, 0)  # 半透明黑色
        self._recording_color = Color.FromArgb(200, 255, 68, 68)  # 录音时红色

    def add_PropertyChanged(self, handler):
        self.PropertyChanged += handler

    def remove_PropertyChanged(self, handler):
        self.PropertyChanged -= handler

    def OnPropertyChanged(self, property_name):
        if self.PropertyChanged is not None:
            self.PropertyChanged(self, PropertyChangedEventArgs(property_name))

    @property
    def IsRecording(self):
        return self._is_recording

    @IsRecording.setter
    def IsRecording(self, value):
        if self._is_recording != value:
            self._is_recording = value
            self.OnPropertyChanged("IsRecording")
            self.OnPropertyChanged("StatusText")
            self.OnPropertyChanged("BackgroundColor")
            self.OnPropertyChanged("CurrentSize")

    @property
    def StatusText(self):
        return "正在录音..." if self._is_recording else "点击开始录音"

    @property
    def BackgroundColor(self):
        return SolidColorBrush(self._recording_color if self._is_recording else self._background_color)

    @property
    def CurrentSize(self):
        return "400,80" if self._is_recording else "250,40"

class ModernOverlayWindow(Window):
    """现代WPF悬浮窗口"""

    def __init__(self):
        # 设置窗口基本属性
        self.WindowStyle = WindowStyle.None
        self.AllowsTransparency = True
        self.Background = Brushes.Transparent
        self.Topmost = True
        self.ResizeMode = ResizeMode.NoResize
        self.ShowInTaskbar = False
        self.Title = "语音转文本悬浮条"

        # 设置初始大小和位置
        self.Width = 250
        self.Height = 40
        self.Left = (Environment.WorkingArea.Width - self.Width) / 2
        self.Top = Environment.WorkingArea.Height - self.Height - 50

        # 创建ViewModel
        self.view_model = OverlayViewModel()
        self.DataContext = self.view_model

        # 设置内容
        self.setup_ui()

        # 设置拖拽功能
        self.setup_drag_functionality()

        # 动画支持
        self.setup_animations()

    def setup_ui(self):
        """设置UI界面"""
        # 创建主Grid
        main_grid = Grid()
        main_grid.Margin = Thickness(10)

        # 创建Border作为背景容器
        self.main_border = Border()
        self.main_border.CornerRadius = CornerRadius(20)
        self.main_border.Background = self.view_model.BackgroundColor

        # 创建TextBlock显示状态文本
        self.status_text = TextBlock()
        self.status_text.Text = self.view_model.StatusText
        self.status_text.Foreground = Brushes.White
        self.status_text.FontSize = 14
        self.status_text.FontWeight = FontWeights.Bold
        self.status_text.HorizontalAlignment = HorizontalAlignment.Center
        self.status_text.VerticalAlignment = VerticalAlignment.Center
        self.status_text.TextWrapping = TextWrapping.Wrap
        self.status_text.Margin = Thickness(15, 8, 15, 8)

        # 绑定属性
        self.setup_bindings()

        # 组装UI
        self.main_border.Child = self.status_text
        main_grid.Children.Add(self.main_border)
        self.Content = main_grid

    def setup_bindings(self):
        """设置数据绑定"""
        # 绑定状态文本
        from System.Windows.Data import Binding
        text_binding = Binding("StatusText")
        text_binding.Source = self.view_model
        self.status_text.SetBinding(TextBlock.TextProperty, text_binding)

        # 绑定背景颜色
        color_binding = Binding("BackgroundColor")
        color_binding.Source = self.view_model
        self.main_border.SetBinding(Border.BackgroundProperty, color_binding)

        # 监听属性变化以触发动画
        self.view_model.PropertyChanged += self.on_view_model_property_changed

    def setup_drag_functionality(self):
        """设置窗口拖拽功能"""
        self.is_dragging = False
        self.drag_start_point = None
        self.original_position = None

        def on_mouse_left_button_down(sender, e):
            self.is_dragging = True
            self.drag_start_point = e.GetPosition(self)
            self.original_position = (self.Left, self.Top)
            self.CaptureMouse()

        def on_mouse_move(sender, e):
            if self.is_dragging and e.LeftButton == MouseButtonState.Pressed:
                current_position = e.GetPosition(self)
                offset_x = current_position.X - self.drag_start_point.X
                offset_y = current_position.Y - self.drag_start_point.Y

                self.Left = self.original_position[0] + offset_x
                self.Top = self.original_position[1] + offset_y

        def on_mouse_left_button_up(sender, e):
            if self.is_dragging:
                self.is_dragging = False
                self.ReleaseMouseCapture()

        self.MouseLeftButtonDown += on_mouse_left_button_down
        self.MouseMove += on_mouse_move
        self.MouseLeftButtonUp += on_mouse_left_button_up

    def setup_animations(self):
        """设置动画效果"""
        # 创建大小变化动画
        self.size_animation = DoubleAnimation()
        self.size_animation.Duration = TimeSpan.FromSeconds(0.3)

    def on_view_model_property_changed(self, sender, e):
        """ViewModel属性变化处理"""
        if e.PropertyName == "IsRecording":
            self.animate_size_change()

    def animate_size_change(self):
        """执行大小变化动画"""
        if self.view_model.IsRecording:
            # 录音状态 - 变大
            new_width = 400
            new_height = 80
        else:
            # 待机状态 - 变小
            new_width = 250
            new_height = 40

        # 宽度动画
        width_animation = DoubleAnimation(new_width, TimeSpan.FromSeconds(0.3))
        self.BeginAnimation(Window.WidthProperty, width_animation)

        # 高度动画
        height_animation = DoubleAnimation(new_height, TimeSpan.FromSeconds(0.3))
        self.BeginAnimation(Window.HeightProperty, height_animation)

    def set_recording_state(self, is_recording):
        """设置录音状态"""
        if self.Dispatcher.CheckAccess():
            self.view_model.IsRecording = is_recording
        else:
            self.Dispatcher.BeginInvoke(
                DispatcherPriority.Normal,
                lambda: setattr(self.view_model, 'IsRecording', is_recording)
            )

    def show_window(self):
        """显示窗口"""
        if self.Dispatcher.CheckAccess():
            self.Show()
        else:
            self.Dispatcher.BeginInvoke(
                DispatcherPriority.Normal,
                lambda: self.Show()
            )

    def close_window(self):
        """关闭窗口"""
        if self.Dispatcher.CheckAccess():
            self.Close()
        else:
            self.Dispatcher.BeginInvoke(
                DispatcherPriority.Normal,
                lambda: self.Close()
            )

class ModernOverlayManager:
    """现代悬浮窗口管理器"""

    def __init__(self):
        self.overlay_window = None
        self.app = None
        self.app_thread = None
        self.command_queue = queue.Queue()
        self.running = True
        self.is_initialized = False

    def _app_thread_func(self):
        """WPF应用线程函数"""
        try:
            # 创建WPF应用
            self.app = Application()

            # 创建悬浮窗口
            self.overlay_window = ModernOverlayWindow()

            # 标记初始化完成
            self.is_initialized = True

            # 启动命令处理
            self._process_commands()

            # 运行应用
            self.app.Run(self.overlay_window)

        except Exception as e:
            print(f"[WPF悬浮窗口] 应用线程错误: {e}")
            import traceback
            traceback.print_exc()

    def _process_commands(self):
        """处理命令队列"""
        try:
            while True:
                try:
                    command = self.command_queue.get_nowait()
                    if command['type'] == 'set_recording':
                        self._set_recording_safe(command['value'])
                    elif command['type'] == 'close':
                        return
                except queue.Empty:
                    break
        except Exception as e:
            print(f"[WPF悬浮窗口] 命令处理错误: {e}")

        if self.running and self.app:
            self.app.Dispatcher.BeginInvoke(
                DispatcherPriority.Normal,
                lambda: self._schedule_next_command_processing()
            )

    def _schedule_next_command_processing(self):
        """调度下一次命令处理"""
        if self.running:
            threading.Timer(0.05, self._process_commands).start()

    def _set_recording_safe(self, recording):
        """安全设置录音状态"""
        if self.overlay_window:
            self.overlay_window.set_recording_state(recording)

    def set_recording(self, recording):
        """设置录音状态（线程安全）"""
        self.command_queue.put({'type': 'set_recording', 'value': recording})

    def start(self):
        """启动悬浮窗口"""
        if not self.is_initialized:
            self.app_thread = threading.Thread(target=self._app_thread_func, daemon=True)
            self.app_thread.start()

            # 等待初始化完成
            timeout = 5.0
            start_time = time.time()
            while not self.is_initialized and time.time() - start_time < timeout:
                time.sleep(0.1)

            if self.is_initialized:
                print("[WPF悬浮窗口] 初始化完成")
            else:
                print("[WPF悬浮窗口] 初始化超时")

    def close(self):
        """关闭悬浮窗口"""
        self.running = False
        self.command_queue.put({'type': 'close'})
        if self.overlay_window:
            self.overlay_window.close_window()

# 全局实例
modern_overlay_manager = None

def create_modern_overlay():
    """创建现代悬浮窗口"""
    global modern_overlay_manager
    if modern_overlay_manager is None:
        modern_overlay_manager = ModernOverlayManager()
        modern_overlay_manager.start()
    return modern_overlay_manager