import tkinter as tk
from tkinter import font
import threading
import queue
import time
import math

class ModernFloatingWidget:
    """现代化悬浮窗口 - 优化的交互设计"""

    def __init__(self):
        print("[现代悬浮窗口] 初始化现代化设计...")
        self.root = None
        self.main_frame = None
        self.canvas = None
        self.animation_id = None
        self.is_recording = False
        self.is_animating = False

        # 尺寸配置
        self.idle_width = 60
        self.idle_height = 10
        self.recording_width = 90
        self.recording_height = 40

        # 颜色配置
        self.idle_color = "#808080"  # 灰色
        self.recording_color = "#000000"  # 黑色
        self.dot_color = "#FFFFFF"  # 白色点阵

        # 动画配置
        self.animation_duration = 400  # 毫秒
        self.animation_steps = 20

        # 音频数据（模拟）
        self.audio_levels = []
        self.animation_phase = 0

        # 线程通信
        self.command_queue = queue.Queue()
        self.running = True

        # 启动GUI线程
        self.gui_thread = threading.Thread(target=self._gui_thread_func, daemon=True)
        self.gui_thread.start()

        # 等待初始化
        time.sleep(1)
        print("[现代悬浮窗口] 初始化完成")

    def _gui_thread_func(self):
        """GUI线程函数"""
        print("[现代悬浮窗口] GUI线程启动...")
        try:
            self.root = tk.Tk()
            print("[现代悬浮窗口] Tk根窗口创建成功")

            # 设置窗口属性
            self._setup_window_properties()

            # 创建UI组件
            self._create_ui_components()

            # 显示窗口
            self._show_window()

            # 启动命令循环
            self._process_commands()

            # 运行主循环
            self.root.mainloop()

        except Exception as e:
            print(f"[现代悬浮窗口] GUI线程错误: {e}")
            import traceback
            traceback.print_exc()

    def _setup_window_properties(self):
        """设置窗口属性"""
        # 基本属性
        self.root.title("语音转文字")
        self.root.configure(bg='white')
        self.root.overrideredirect(True)  # 无边框
        self.root.attributes('-topmost', True)  # 置顶
        self.root.attributes('-transparentcolor', 'white')  # 白色透明

        # 计算屏幕中心位置（底部）
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()

        # 底部居中，距离底部80px
        x = (screen_width - self.idle_width) // 2
        y = screen_height - 80 - self.idle_height

        self.root.geometry(f"{self.idle_width}x{self.idle_height}+{x}+{y}")
        self.root.resizable(False, False)

        print(f"[现代悬浮窗口] 窗口位置: {x}x{y}, 尺寸: {self.idle_width}x{self.idle_height}")

    def _create_ui_components(self):
        """创建UI组件"""
        # 主框架
        self.main_frame = tk.Frame(self.root, bg='white', bd=0, relief='flat')
        self.main_frame.pack(fill='both', expand=True)

        # 画布用于绘制自定义形状
        self.canvas = tk.Canvas(
            self.main_frame,
            bg='white',
            bd=0,
            highlightthickness=0,
            width=self.idle_width,
            height=self.idle_height
        )
        self.canvas.pack(fill='both', expand=True)

        # 绘制初始状态（灰色椭圆）
        self._draw_idle_state()

        # 绑定拖拽事件
        self._setup_dragging()

        print("[现代悬浮窗口] UI组件创建完成")

    def _draw_idle_state(self):
        """绘制未触发状态（灰色圆角矩形 + 白色边框）"""
        self.canvas.delete("all")

        # 绘制灰色圆角矩形背景和白色边框
        corner_radius = 3
        margin = 1

        # 先绘制白色边框（稍大一些）
        self._draw_rounded_rectangle(
            margin, margin,
            self.idle_width - margin, self.idle_height - margin,
            corner_radius, "#FFFFFF"
        )

        # 再绘制灰色内部（稍小一些）
        inner_margin = margin + 1
        self._draw_rounded_rectangle(
            inner_margin, inner_margin,
            self.idle_width - inner_margin, self.idle_height - inner_margin,
            corner_radius - 1, self.idle_color
        )

        # 添加一个小的白色指示点，类似网页滚动条
        dot_margin = 3
        self.canvas.create_oval(
            self.idle_width - dot_margin - 2, (self.idle_height - 2) // 2,
            self.idle_width - dot_margin, (self.idle_height + 2) // 2,
            fill="#FFFFFF",
            outline="#FFFFFF"
        )

    def _draw_recording_state(self):
        """绘制录音状态（黑色圆角矩形 + 白色边框 + 动态点阵）"""
        self.canvas.delete("all")

        width = self.recording_width
        height = self.recording_height

        # 使用更简单的圆角矩形绘制方法
        corner_radius = 10  # 稍大的圆角半径，更美观
        border_width = 3    # 增加边框宽度，更明显

        # 绘制白色边框背景（整个区域）
        self._draw_simple_rounded_rectangle(0, 0, width, height, corner_radius, "#FFFFFF")

        # 绘制黑色内部（稍小一些）
        self._draw_simple_rounded_rectangle(
            border_width, border_width,
            width - border_width, height - border_width,
            corner_radius - 1, self.recording_color
        )

        # 绘制动态点阵
        self._draw_animated_dots()

    def _draw_simple_rounded_rectangle(self, x1, y1, x2, y2, radius, color):
        """绘制简单的圆角矩形 - 使用椭圆和矩形组合"""
        # 创建四个圆角
        self.canvas.create_oval(x1, y1, x1 + 2*radius, y1 + 2*radius, fill=color, outline=color)
        self.canvas.create_oval(x2 - 2*radius, y1, x2, y1 + 2*radius, fill=color, outline=color)
        self.canvas.create_oval(x2 - 2*radius, y2 - 2*radius, x2, y2, fill=color, outline=color)
        self.canvas.create_oval(x1, y2 - 2*radius, x1 + 2*radius, y2, fill=color, outline=color)

        # 创建中间矩形部分
        self.canvas.create_rectangle(x1 + radius, y1, x2 - radius, y2, fill=color, outline=color)
        self.canvas.create_rectangle(x1, y1 + radius, x2, y2 - radius, fill=color, outline=color)

        return 1  # 返回一个ID，保持兼容性

    def _draw_rounded_rectangle(self, x1, y1, x2, y2, radius, color):
        """绘制圆角矩形（备用方法）"""
        points = []

        # 左上角弧
        points.extend([x1 + radius, y1, x1 + radius, y1, x1, y1 + radius, x1, y1 + radius])
        # 左下角弧
        points.extend([x1, y2 - radius, x1, y2 - radius, x1 + radius, y2, x1 + radius, y2])
        # 右下角弧
        points.extend([x2 - radius, y2, x2 - radius, y2, x2, y2 - radius, x2, y2 - radius])
        # 右上角弧
        points.extend([x2, y1 + radius, x2, y1 + radius, x2 - radius, y1, x2 - radius, y1])

        self.canvas.create_polygon(points, fill=color, outline=color, smooth=True)

    def _draw_animated_dots(self):
        """绘制动态点阵动画"""
        # 考虑边框宽度，调整点阵位置
        border_width = 3
        center_x = self.recording_width // 2
        center_y = self.recording_height // 2

        # 创建多个点，形成律动的视觉效果
        num_dots = 5
        dot_radius = 2
        spacing = 10  # 增加间距，确保点在边框内

        for i in range(num_dots):
            # 计算每个点的位置
            x_offset = (i - (num_dots - 1) / 2) * spacing

            # 计算律动效果
            wave_value = math.sin(self.animation_phase + i * 0.5) * 0.3 + 0.7
            current_radius = dot_radius * wave_value

            # 绘制点（白色点，在黑色背景上）
            self.canvas.create_oval(
                center_x + x_offset - current_radius,
                center_y - current_radius,
                center_x + x_offset + current_radius,
                center_y + current_radius,
                fill=self.dot_color,
                outline=self.dot_color
            )

    def _setup_dragging(self):
        """设置拖拽功能"""
        self.drag_start_x = 0
        self.drag_start_y = 0

        def start_drag(event):
            self.drag_start_x = event.x_root - self.root.winfo_x()
            self.drag_start_y = event.y_root - self.root.winfo_y()

        def do_drag(event):
            x = event.x_root - self.drag_start_x
            y = event.y_root - self.drag_start_y
            self.root.geometry(f"+{x}+{y}")

        # 绑定拖拽事件
        self.root.bind("<Button-1>", start_drag)
        self.root.bind("<B1-Motion>", do_drag)
        self.canvas.bind("<Button-1>", start_drag)
        self.canvas.bind("<B1-Motion>", do_drag)

    def _show_window(self):
        """显示窗口"""
        self.root.update()
        self.root.deiconify()
        print("[现代悬浮窗口] 窗口已显示")

    def _process_commands(self):
        """处理命令队列"""
        try:
            while True:
                try:
                    command = self.command_queue.get_nowait()
                    if command['type'] == 'set_recording':
                        self._set_recording_state(command['value'])
                    elif command['type'] == 'close':
                        return
                except queue.Empty:
                    break
        except Exception as e:
            print(f"[现代悬浮窗口] 命令处理错误: {e}")

        if self.running and self.root:
            # 继续动画
            self._animate()
            # 继续下一个循环
            self.root.after(50, self._process_commands)

    def _animate(self):
        """动画更新"""
        if self.is_recording:
            # 更新动画相位
            self.animation_phase += 0.2
            # 重绘动态点阵
            self._draw_recording_state()

    def _set_recording_state(self, recording):
        """设置录音状态"""
        if not self.root:
            return

        if self.is_recording == recording:
            return

        self.is_recording = recording
        print(f"[现代悬浮窗口] 状态切换: {'录音' if recording else '待机'}")

        # 执行过渡动画
        self._animate_transition(recording)

    def _animate_transition(self, to_recording):
        """执行过渡动画"""
        if self.is_animating:
            return

        self.is_animating = True

        # 获取目标尺寸
        target_width = self.recording_width if to_recording else self.idle_width
        target_height = self.recording_height if to_recording else self.idle_height

        # 获取当前尺寸
        current_width = self.idle_width if not to_recording else self.recording_width
        current_height = self.idle_height if not to_recording else self.recording_height

        # 动画参数
        steps = self.animation_steps
        duration = self.animation_duration
        step_duration = duration // steps

        def animate_step(step):
            if step > steps or not self.running:
                self.is_animating = False
                # 确保最终状态正确
                if to_recording:
                    self._draw_recording_state()
                else:
                    self._draw_idle_state()
                return

            # 计算插值
            progress = step / steps
            # 使用缓动函数
            eased_progress = self._ease_in_out_cubic(progress)

            # 计算当前尺寸
            current_w = current_width + (target_width - current_width) * eased_progress
            current_h = current_height + (target_height - current_height) * eased_progress

            # 更新窗口尺寸
            if self.root:
                # 重新计算位置（保持底部居中）
                screen_width = self.root.winfo_screenwidth()
                screen_height = self.root.winfo_screenheight()
                x = (screen_width - int(current_w)) // 2
                y = screen_height - 80 - int(current_h)

                self.root.geometry(f"{int(current_w)}x{int(current_h)}+{x}+{y}")

                # 更新画布尺寸
                self.canvas.config(width=int(current_w), height=int(current_h))

                # 重绘内容
                if to_recording:
                    self._draw_recording_state()
                else:
                    self._draw_idle_state()

            # 继续下一步
            if self.root:
                self.root.after(step_duration, lambda: animate_step(step + 1))

        # 开始动画
        animate_step(0)

    def _ease_in_out_cubic(self, t):
        """缓动函数 - ease in out cubic"""
        if t < 0.5:
            return 4 * t * t * t
        else:
            return 1 - math.pow(-2 * t + 2, 3) / 2

    def set_recording(self, recording):
        """线程安全地设置录音状态"""
        self.command_queue.put({'type': 'set_recording', 'value': recording})

    def close(self):
        """关闭窗口"""
        print("[现代悬浮窗口] 关闭窗口")
        self.running = False
        self.command_queue.put({'type': 'close'})
        if self.root:
            try:
                self.root.quit()
            except:
                pass

# 全局实例
modern_floating_widget = None

def create_modern_floating_widget():
    """创建现代化悬浮窗口"""
    global modern_floating_widget
    if modern_floating_widget is None:
        modern_floating_widget = ModernFloatingWidget()
    return modern_floating_widget