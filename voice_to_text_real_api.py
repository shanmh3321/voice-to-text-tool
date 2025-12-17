import os
import sys
import json
import time
import threading
import tempfile
from pathlib import Path
import queue

import sounddevice as sd
import wave
import keyboard
import pyperclip
import requests
from statistics_manager import StatisticsManager
from settings_server import create_settings_server
# 通知系统 - 使用Windows原生实现以避免PyInstaller问题
try:
    # 使用我们的通知包装器，自动处理PyInstaller环境
    from notification_wrapper import notify
    NOTIFICATION_AVAILABLE = True
except ImportError:
    try:
        # 尝试使用plyer（开发环境）
        from plyer import notification
        notify = notification.notify
        NOTIFICATION_AVAILABLE = True
    except (ImportError, NotImplementedError):
        # 最后的降级方案
        NOTIFICATION_AVAILABLE = False
        def notify(title="语音转文本", message="", timeout=3, **kwargs):
            """Fallback notification that just prints to console"""
            print(f"[{title}] {message}")
import pystray
from PIL import Image
import pyautogui
import numpy as np
import dashscope
import winsound
import threading
import ctypes
from ctypes import wintypes
import win32con

# 导入新的WPF悬浮窗口和增强音效模块
WPF_AVAILABLE = False
ENHANCED_SOUND_AVAILABLE = False
MODERN_WIDGET_AVAILABLE = False

# Windows API函数声明
try:
    user32 = ctypes.windll.user32
    # GetAsyncKeyState函数 - 获取按键的实时状态
    user32.GetAsyncKeyState.restype = wintypes.SHORT
    user32.GetAsyncKeyState.argtypes = [wintypes.INT]

    # Virtual key codes for Windows keys
    VK_LWIN = 0x5B  # Left Windows key
    VK_RWIN = 0x5C  # Right Windows key
    VK_MENU = 0x12  # Alt key (通用)
    VK_LMENU = 0xA4  # Left Alt key
    VK_RMENU = 0xA5  # Right Alt key
    VK_CONTROL = 0x11  # Control key (通用)
    VK_LCONTROL = 0xA2  # Left Control key
    VK_RCONTROL = 0xA3  # Right Control key
    VK_SHIFT = 0x10  # Shift key (通用)
    VK_LSHIFT = 0xA0  # Left Shift key
    VK_RSHIFT = 0xA1  # Right Shift key
    VK_FN = 0x7D  # Function key (Fn key) - 注意：这个键码可能不准确

    # Fn键的特殊处理
    # 注意：Fn键通常是硬件级别的按键，不一定能被标准Windows API检测到
    # 以下是一些可能的替代方案
    VK_SPECIAL_FN = 0x15D  # 某些键盘使用的扩展Fn键码
    VK_EXTENDED_FN = 0xFF  # 扩展键码范围

    WIN32_AVAILABLE = True
except Exception as e:
    WIN32_AVAILABLE = False

def get_real_keyboard_state():
    """获取真实的键盘状态"""
    if not WIN32_AVAILABLE:
        return {}

    try:
        pressed_keys = set()

        # 检查Win键状态
        if user32.GetAsyncKeyState(VK_LWIN) & 0x8000:
            pressed_keys.add('win')
        if user32.GetAsyncKeyState(VK_RWIN) & 0x8000:
            pressed_keys.add('win')

        # 检查Alt键状态 - 区分左右Alt键
        if user32.GetAsyncKeyState(VK_MENU) & 0x8000:  # 通用Alt键
            pressed_keys.add('alt')
        if user32.GetAsyncKeyState(VK_LMENU) & 0x8000:  # 左Alt键
            pressed_keys.add('left alt')
            pressed_keys.add('alt')  # 同时添加通用标识
        if user32.GetAsyncKeyState(VK_RMENU) & 0x8000:  # 右Alt键
            pressed_keys.add('right alt')
            pressed_keys.add('alt')  # 同时添加通用标识

        # 检查Ctrl键状态 - 区分左右Ctrl键
        if user32.GetAsyncKeyState(VK_CONTROL) & 0x8000:  # 通用Ctrl键
            pressed_keys.add('ctrl')
        if user32.GetAsyncKeyState(VK_LCONTROL) & 0x8000:  # 左Ctrl键
            pressed_keys.add('left ctrl')
            pressed_keys.add('ctrl')  # 同时添加通用标识
        if user32.GetAsyncKeyState(VK_RCONTROL) & 0x8000:  # 右Ctrl键
            pressed_keys.add('right ctrl')
            pressed_keys.add('ctrl')  # 同时添加通用标识

        # 检查Shift键状态
        if user32.GetAsyncKeyState(VK_SHIFT) & 0x8000:
            pressed_keys.add('shift')

        # 检查Fn键状态 - 尝试多种方法
        # 方法1: 标准虚拟键码
        if user32.GetAsyncKeyState(VK_FN) & 0x8000:
            pressed_keys.add('fn')
        # 方法2: 扩展虚拟键码
        elif user32.GetAsyncKeyState(VK_SPECIAL_FN) & 0x8000:
            pressed_keys.add('fn')
        # 方法3: 尝试其他可能的Fn键码
        else:
            # 尝试一些常见的Fn键码
            possible_fn_codes = [0x15D, 0x1D, 0x3D, 0x5D, 0x6D, 0x8D, 0x9D, 0xAD, 0xBD, 0xCD, 0xDD, 0xED, 0xFD]
            for code in possible_fn_codes:
                if user32.GetAsyncKeyState(code) & 0x8000:
                    pressed_keys.add('fn')
                    break

        return pressed_keys
    except Exception as e:
        return set()

# 延迟加载WPF模块，只在需要时加载
def try_import_wpf():
    global WPF_AVAILABLE
    try:
        from wpf_overlay_wrapper import create_wpf_overlay, get_wpf_overlay
        WPF_AVAILABLE = True
        return True
    except Exception as e:
        WPF_AVAILABLE = False
        return False

def try_import_modern_widget():
    """导入现代化悬浮窗口"""
    global MODERN_WIDGET_AVAILABLE
    try:
        from modern_floating_widget import ModernFloatingWidget, create_modern_floating_widget
        MODERN_WIDGET_AVAILABLE = True
        return True
    except Exception as e:
        MODERN_WIDGET_AVAILABLE = False
        return False

try:
    from enhanced_sound_player import create_enhanced_sound_player, get_enhanced_sound_player
    ENHANCED_SOUND_AVAILABLE = True
except Exception as e:
    ENHANCED_SOUND_AVAILABLE = False

class SoundPlayer:
    """简单的音效播放器"""

    def __init__(self, config):
        self.config = config
        self.enabled = config.get('enable_sound_effects', True)
        self.start_freq = config.get('sound_start_freq', 800)
        self.start_duration = config.get('sound_start_duration', 150)
        self.stop_freq = config.get('sound_stop_freq', 400)
        self.stop_duration = config.get('sound_stop_duration', 200)

    def play_start_sound(self):
        """播放开始录音音效"""
        if not self.enabled:
            return
        try:
            winsound.Beep(self.start_freq, self.start_duration)
        except Exception as e:
            pass

    def play_stop_sound(self):
        """播放停止录音音效"""
        if not self.enabled:
            return
        try:
            winsound.Beep(self.stop_freq, self.stop_duration)
        except Exception as e:
            pass

    def play_start_sound_async(self):
        """异步播放开始录音音效"""
        if self.enabled:
            threading.Thread(target=self.play_start_sound, daemon=True).start()

    def play_stop_sound_async(self):
        """异步播放停止录音音效"""
        if self.enabled:
            threading.Thread(target=self.play_stop_sound, daemon=True).start()

# 热键映射配置
HOTKEY_MAPPING = {
    'alt': 'alt',
    'left alt': 'left alt',
    'right alt': 'right alt',
    'ctrl': 'ctrl',
    'left ctrl': 'left ctrl',
    'right ctrl': 'right ctrl',
    'shift': 'shift',
    'left shift': 'left shift',
    'right shift': 'right shift',
    'win': 'windows',  # Windows键 - 标准名称
    'windows': 'windows',  # Windows键别名
    'left windows': 'windows',  # 左Windows键
    'right windows': 'windows',  # 右Windows键
    'meta': 'windows',  # Meta键（在某些系统中）
    'left meta': 'windows',  # 左Meta键
    'right meta': 'windows',  # 右Meta键
    'cmd': 'windows',  # Command键（Mac键盘）
    'command': 'windows',  # Command键
    'fn': 'fn',  # Function key
    'function': 'fn',  # Function key别名
    'f1': 'f1', 'f2': 'f2', 'f3': 'f3', 'f4': 'f4', 'f5': 'f5',
    'f6': 'f6', 'f7': 'f7', 'f8': 'f8', 'f9': 'f9', 'f10': 'f10',
    'f11': 'f11', 'f12': 'f12',
    'space': 'space',
    'enter': 'enter',
    'tab': 'tab',
    'a': 'a', 'b': 'b', 'c': 'c', 'd': 'd', 'e': 'e', 'f': 'f',
    'g': 'g', 'h': 'h', 'i': 'i', 'j': 'j', 'k': 'k', 'l': 'l',
    'm': 'm', 'n': 'n', 'o': 'o', 'p': 'p', 'q': 'q', 'r': 'r',
    's': 's', 't': 't', 'u': 'u', 'v': 'v', 'w': 'w', 'x': 'x',
    'y': 'y', 'z': 'z',
    '0': '0', '1': '1', '2': '2', '3': '3', '4': '4',
    '5': '5', '6': '6', '7': '7', '8': '8', '9': '9'
}

# 组合键配置 - 仅支持左右Ctrl/Alt和Win键
COMBINATION_KEYS = {
    # 单键
    'left ctrl': {'keys': ['left ctrl'], 'name': '左Ctrl'},
    'right ctrl': {'keys': ['right ctrl'], 'name': '右Ctrl'},
    'left alt': {'keys': ['left alt'], 'name': '左Alt'},
    'right alt': {'keys': ['right alt'], 'name': '右Alt'},
    'win': {'keys': ['win'], 'name': 'Win'},
    
    # 两键组合 - Ctrl + Alt
    'left ctrl+left alt': {'keys': ['left ctrl', 'left alt'], 'name': '左Ctrl+左Alt'},
    'left ctrl+right alt': {'keys': ['left ctrl', 'right alt'], 'name': '左Ctrl+右Alt'},
    'right ctrl+left alt': {'keys': ['right ctrl', 'left alt'], 'name': '右Ctrl+左Alt'},
    'right ctrl+right alt': {'keys': ['right ctrl', 'right alt'], 'name': '右Ctrl+右Alt'},
    
    # 两键组合 - Ctrl + Win
    'left ctrl+win': {'keys': ['left ctrl', 'win'], 'name': '左Ctrl+Win'},
    'right ctrl+win': {'keys': ['right ctrl', 'win'], 'name': '右Ctrl+Win'},
    
    # 两键组合 - Alt + Win
    'left alt+win': {'keys': ['left alt', 'win'], 'name': '左Alt+Win'},
    'right alt+win': {'keys': ['right alt', 'win'], 'name': '右Alt+Win'},
    
    # 兼容性别名（顺序不同）
    'win+left ctrl': {'keys': ['left ctrl', 'win'], 'name': 'Win+左Ctrl'},
    'win+right ctrl': {'keys': ['right ctrl', 'win'], 'name': 'Win+右Ctrl'},
    'win+left alt': {'keys': ['left alt', 'win'], 'name': 'Win+左Alt'},
    'win+right alt': {'keys': ['right alt', 'win'], 'name': 'Win+右Alt'},
}

# 热键友好名称映射
HOTKEY_FRIENDLY_NAMES = {
    'alt': 'Alt',
    'left alt': '左Alt',
    'right alt': '右Alt',
    'ctrl': 'Ctrl',
    'left ctrl': '左Ctrl',
    'right ctrl': '右Ctrl',
    'shift': 'Shift',
    'left shift': '左Shift',
    'right shift': '右Shift',
    'win': 'Win',  # Windows键
    'windows': 'Win',  # Windows键别名
    'space': '空格键',
    'enter': '回车键',
    'tab': 'Tab键',
    'fn': 'Fn键',  # Function键
    'left ctrl': '左Ctrl',
    'right ctrl': '右Ctrl'
}

class CombinationKeyDetector:
    """组合键检测器"""
    def __init__(self, combination_config):
        self.combination_config = combination_config
        self.required_keys = set(combination_config['keys'])
        self.pressed_keys = set()
        self.name = combination_config['name']

    def is_key_in_combination(self, key):
        """检查按键是否在组合中"""
        return key in self.required_keys

    def on_key_press(self, key):
        """按键按下事件"""
        if key in self.required_keys:
            self.pressed_keys.add(key)

    def on_key_release(self, key):
        """按键释放事件"""
        if key in self.pressed_keys:
            self.pressed_keys.remove(key)

    def is_combination_active(self):
        """检查组合键是否完全激活"""
        return len(self.pressed_keys) == len(self.required_keys)

    def is_partially_active(self):
        """检查组合键是否部分激活"""
        return len(self.pressed_keys) > 0

    def reset(self):
        """重置状态"""
        self.pressed_keys.clear()

# 线程安全的悬浮窗口类
class FloatingWidgetThreadSafe:
    def __init__(self):
        self.root = None
        self.status_label = None
        self.frame = None
        self.is_recording = False
        self.normal_size = 60  # 未录音状态宽度
        self.recording_size = 90  # 录音状态宽度
        self.normal_height = 10  # 未录音状态高度
        self.recording_height = 40  # 录音状态高度
        self.current_size = self.normal_size
        self.current_height = self.normal_height

        # 使用队列进行线程间通信
        self.command_queue = queue.Queue()
        self.running = True

        # 启动GUI线程
        self.gui_thread = threading.Thread(target=self._gui_thread_func, daemon=True)
        self.gui_thread.start()

        # 等待GUI初始化完成
        time.sleep(1)  # 给GUI更多时间初始化

        # 显示窗口
        self.show_window()

    def _gui_thread_func(self):
        """GUI线程函数"""
        try:
            # 导入tkinter必须在GUI线程中
            import tkinter as tk
            from tkinter import font

            # 添加圆角矩形函数 - 创建椭圆形的圆角矩形
            def create_rounded_rectangle(canvas, x1, y1, x2, y2, radius=5, **kwargs):
                """在Canvas上创建圆角矩形 - 使用椭圆角"""
                # 设置默认样式
                fill_color = kwargs.get('fill', 'gray')
                outline_color = kwargs.get('outline', 'white')
                outline_width = kwargs.get('width', 2)

                # 创建主体矩形（内部填充）
                canvas.create_rectangle(x1+radius, y1, x2-radius, y2, fill=fill_color, outline=fill_color)
                canvas.create_rectangle(x1, y1+radius, x2, y2-radius, fill=fill_color, outline=fill_color)

                # 创建四个圆角
                canvas.create_oval(x1, y1, x1+2*radius, y1+2*radius, fill=fill_color, outline=fill_color)
                canvas.create_oval(x2-2*radius, y1, x2, y1+2*radius, fill=fill_color, outline=fill_color)
                canvas.create_oval(x2-2*radius, y2-2*radius, x2, y2, fill=fill_color, outline=fill_color)
                canvas.create_oval(x1, y2-2*radius, x1+2*radius, y2, fill=fill_color, outline=fill_color)

                # 创建边框
                if outline_width > 0:
                    # 边框线
                    canvas.create_line(x1+radius, y1, x2-radius, y1, fill=outline_color, width=outline_width)
                    canvas.create_line(x2, y1+radius, x2, y2-radius, fill=outline_color, width=outline_width)
                    canvas.create_line(x2-radius, y2, x1+radius, y2, fill=outline_color, width=outline_width)
                    canvas.create_line(x1, y2-radius, x1, y1+radius, fill=outline_color, width=outline_width)

                    # 角上的弧线
                    canvas.create_arc(x1, y1, x1+2*radius, y1+2*radius, start=90, extent=90, style='arc', outline=outline_color, width=outline_width)
                    canvas.create_arc(x2-2*radius, y1, x2, y1+2*radius, start=0, extent=90, style='arc', outline=outline_color, width=outline_width)
                    canvas.create_arc(x2-2*radius, y2-2*radius, x2, y2, start=270, extent=90, style='arc', outline=outline_color, width=outline_width)
                    canvas.create_arc(x1, y2-2*radius, x1+2*radius, y2, start=180, extent=90, style='arc', outline=outline_color, width=outline_width)

                return 1  # 返回一个ID

            self.root = tk.Tk()

            # 设置窗口属性 - 使用保守但有效的设置
            self.root.title("语音转文本")
            self.root.geometry(f"{self.normal_size}x{self.normal_height}+100+100")  # 屏幕左上角位置
            self.root.configure(bg='white')  # 白色背景用于边框
            self.root.attributes('-topmost', True)  # 置顶显示
            self.root.overrideredirect(True)  # 无边框
            self.root.attributes('-transparentcolor', 'white')  # 透明背景支持
            self.root.wm_attributes('-transparent', True)  # 窗口透明

            # 创建主框架 - 使用Canvas实现圆角矩形
            self.canvas = tk.Canvas(
                self.root,
                bg='white',
                highlightthickness=0,
                width=self.normal_size,
                height=self.normal_height
            )
            self.canvas.pack(fill=tk.BOTH, expand=True)

            # 创建圆角矩形
            self.status_rect = self.canvas.create_rounded_rectangle(
                2, 2, self.normal_size-2, self.normal_height-2,
                radius=5,
                fill='#4CAF50',
                outline='white',
                width=2
            )

            # 创建状态文本
            self.status_text = self.canvas.create_text(
                self.normal_size//2, self.normal_height//2,
                text="待机",
                fill='white',
                font=('Arial', 8, 'bold'),
                anchor='center'
            )

            # 创建标签显示状态
            self.status_label = tk.Label(
                self.frame,
                text="待机",
                bg='#4CAF50',
                fg='white',
                font=('Arial', 12, 'bold')
            )
            self.status_label.pack(expand=True)

            # 允许拖动
            self.make_draggable()

            # 绑定圆角矩形函数到canvas
            self.canvas.create_rounded_rectangle = lambda *args, **kwargs: create_rounded_rectangle(self.canvas, *args, **kwargs)

            # 显示窗口（关键步骤！）
            self.root.update()
            self.root.deiconify()  # 确保窗口显示

            # 启动命令处理循环
            self._process_commands()

            # 运行主循环
            self.root.mainloop()

        except Exception as e:
            import traceback
            traceback.print_exc()

    def _process_commands(self):
        """处理命令队列"""
        try:
            # 处理所有待处理的命令
            while True:
                try:
                    command = self.command_queue.get_nowait()
                    if command['type'] == 'set_recording':
                        self._set_recording_safe(command['value'])
                    elif command['type'] == 'show_window':
                        self._show_window_safe()
                    elif command['type'] == 'close':
                        return  # 退出处理
                except queue.Empty:
                    break
        except Exception as e:
            pass

        if self.running and self.root:
            # 继续下一个循环
            self.root.after(50, self._process_commands)  # 更频繁的检查

    def _show_window_safe(self):
        """在主线程中安全显示窗口"""
        if not self.root:
            return

        try:
            # 确保窗口显示
            self.root.update()
            self.root.deiconify()
        except Exception as e:
            print(f"[悬浮窗口] 显示窗口错误: {e}")

    def _set_recording_safe(self, recording):
        """在主线程中安全设置录音状态"""
        if not self.root or not self.canvas:
            return

        try:
            self.is_recording = recording

            # 清除之前的元素
            self.canvas.delete("all")

            # 获取目标尺寸
            target_width = self.recording_size if recording else self.normal_size
            target_height = self.recording_height if recording else self.normal_height

            # 更新窗口大小
            self.root.geometry(f"{target_width}x{target_height}+50+50")
            self.canvas.config(width=target_width, height=target_height)

            # 更新状态文字和颜色
            status = "录音" if recording else "待机"
            color = "red" if recording else "green"
            font_size = 10 if recording else 8

            # 创建新的圆角矩形
            self.status_rect = self.canvas.create_rounded_rectangle(
                2, 2, target_width-2, target_height-2,
                radius=5,
                fill=color,
                outline='white',
                width=2
            )

            # 创建状态文本
            self.status_text = self.canvas.create_text(
                target_width//2, target_height//2,
                text=status,
                fill='white',
                font=('Arial', font_size, 'bold'),
                anchor='center'
            )


        except Exception as e:
            pass

    def make_draggable(self):
        """使窗口可拖动"""
        def start_drag(event):
            self.x = event.x
            self.y = event.y

        def do_drag(event):
            x = self.root.winfo_pointerx() - self.x
            y = self.root.winfo_pointery() - self.y
            self.root.geometry(f"+{x}+{y}")

        if self.root:
            self.root.bind("<Button-1>", start_drag)
            self.root.bind("<B1-Motion>", do_drag)
            # 同时绑定到canvas
            if hasattr(self, 'canvas') and self.canvas:
                self.canvas.bind("<Button-1>", start_drag)
                self.canvas.bind("<B1-Motion>", do_drag)

    def set_recording(self, recording):
        """线程安全地设置录音状态"""
        self.command_queue.put({'type': 'set_recording', 'value': recording})

    def show_window(self):
        """显示窗口（线程安全）"""
        if self.root:
            self.command_queue.put({'type': 'show_window'})

    def show(self):
        """显示窗口（非阻塞）"""
        self.show_window()  # 使用线程安全的方法显示窗口

    def close(self):
        """关闭窗口"""
        self.running = False
        self.command_queue.put({'type': 'close'})
        if self.root:
            try:
                self.root.quit()
            except:
                pass

# 全局实例
floating_widget = None
wpf_overlay_instance = None

def create_floating_widget():
    global floating_widget
    if floating_widget is None:
        floating_widget = FloatingWidgetThreadSafe()
    return floating_widget

def create_wpf_overlay():
    global wpf_overlay_instance
    if wpf_overlay_instance is None:
        try:
            from wpf_overlay_wrapper import create_wpf_overlay as create_wpf
            wpf_overlay_instance = create_wpf()
        except Exception as e:
            raise
    return wpf_overlay_instance

# 语音识别API调用类
class SpeechToTextAPI:
    def __init__(self, config):
        self.config = config
        self.setup_api_config()

    def setup_api_config(self):
        """设置API配置"""
        # 使用DashScope官方API
        self.api_key = self.config.get('api_key', 'sk-b3da0ede677349a5951463e88ebdd659')
        self.language = self.config.get('language', 'zh')
        self.enable_lid = self.config.get('enable_lid', True)
        self.enable_itn = self.config.get('enable_itn', False)

    def recognize_speech(self, audio_file_path):
        """调用语音识别API"""

        try:
            # 使用DashScope官方API示例
            messages = [
                {
                    "role": "system",
                    "content": [
                        # 此处用于配置定制化识别的Context
                        {"text": ""},
                    ]
                },
                {
                    "role": "user",
                    "content": [
                        {"audio": audio_file_path},  # 使用本地音频文件路径
                    ]
                }
            ]

            response = dashscope.MultiModalConversation.call(
                api_key=self.api_key,  # 使用从配置获取的API密钥
                model="qwen3-asr-flash",
                messages=messages,
                result_format="message",
                asr_options={
                    "language": self.language,  # 可选，若已知音频的语种，可通过该参数指定待识别语种，以提升识别准确率
                    "enable_lid": self.enable_lid,
                    "enable_itn": self.enable_itn
                }
            )

            # 解析响应
            if response.status_code == 200:
                # 从响应中提取文本
                if hasattr(response, 'output') and response.output:
                    if isinstance(response.output, dict) and 'choices' in response.output:
                        choices = response.output['choices']
                        if choices and len(choices) > 0:
                            choice = choices[0]
                            if 'message' in choice and 'content' in choice['message']:
                                content = choice['message']['content']
                                if isinstance(content, list) and len(content) > 0:
                                    text_content = content[0].get('text', '')
                                    return text_content, 0.95  # DashScope不提供置信度，使用默认值

                # 备用解析方法
                text = str(response).replace("<Response [200]>", "").strip()
                if text:
                    return text, 0.95
                else:
                    return "", 0.0
            else:
                # 返回空字符串和0置信度表示失败
                return "", 0.0

        except Exception as e:
            # notify(
            #     title="API错误",
            #     message=f"语音识别失败: {str(e)}",
            #     timeout=3
            # )
            return "", 0.0

def get_app_directory():
    """获取应用程序目录（兼容 PyInstaller 打包环境）"""
    if getattr(sys, 'frozen', False):
        # 如果是打包后的可执行文件
        # 使用可执行文件所在目录
        return os.path.dirname(sys.executable)
    else:
        # 如果是开发环境
        return os.path.dirname(os.path.abspath(__file__))

class VoiceToTextTrayApp:
    def __init__(self):
        # 使用应用程序目录
        app_dir = get_app_directory()
        self.config_file = os.path.join(app_dir, "config.json")
        print(f"[主程序] 配置文件路径: {self.config_file}")
        print(f"[主程序] 应用目录: {app_dir}")
        
        self.config = self.load_config()

        self.is_recording = False
        self.recording_start_time = None
        self.audio_filename = None
        self.frames = []
        self.hotkey_enabled = True
        self.floating_widget = None
        self.hotkey_pressed = False  # 改为通用名称，不特定于alt
        self.tray_icon = None
        self.recording_thread = None  # 录音线程
        self.speech_api = None  # 语音识别API实例
        self.converting = False  # 防止重复转换的标志
        self.fn_monitor_thread = None  # Fn键监控线程
        self.alt_monitor_thread = None  # Alt键监控线程
        self.ctrl_monitor_thread = None  # Ctrl键监控线程

        # 热键配置
        self.hotkey = self.config.get('hotkey', 'f1').lower()
        self.is_combination_key = '+' in self.hotkey
        self.combination_detector = None
        self.hotkey_keyboard_name = self.get_hotkey_keyboard_name()
        self.hotkey_friendly_name = self.get_hotkey_friendly_name()

        # 立即输出配置信息调试用
        print(f"[DEBUG] 配置文件热键: {self.config.get('hotkey', '未找到')}")
        print(f"[DEBUG] 实际使用热键: {self.hotkey}")
        print(f"[DEBUG] 是否为组合键: {self.is_combination_key}")
        print(f"[DEBUG] 键盘名称: {self.hotkey_keyboard_name}")
        print(f"[DEBUG] 友好名称: {self.hotkey_friendly_name}")

        # 如果是组合键，初始化检测器
        if self.is_combination_key:
            if self.hotkey in COMBINATION_KEYS:
                self.combination_detector = CombinationKeyDetector(COMBINATION_KEYS[self.hotkey])
            else:
                self.is_combination_key = False  # 回退到单键模式

        # 初始化音效播放器
        if ENHANCED_SOUND_AVAILABLE and self.config.get('use_enhanced_sounds', True):
            self.sound_player = create_enhanced_sound_player(self.config)
        else:
            self.sound_player = SoundPlayer(self.config)

        # 音频参数
        self.format = np.int16
        self.channels = 1
        self.rate = 16000
        self.chunk = 1024

        # 最大录音时长（秒）
        self.max_recording_time = 180

        # 初始化语音识别API
        self.speech_api = SpeechToTextAPI(self.config)

        # 初始化统计管理器
        self.stats_manager = StatisticsManager()

        # 初始化设置服务器
        self.settings_server = None
        self.settings_server_port = 8080

        # 创建系统托盘图标
        self.create_tray_icon()

    def load_config(self):
        """加载配置文件"""
        default_config = {
            "api_key": "sk-b3da0ede677349a5951463e88ebdd659",
            "hotkey": "right alt",  # 可以设置为组合键如 "ctrl+alt", "ctrl+f1", 或者 "fn"
            "language": "zh",
            "enable_lid": True,
            "enable_itn": False,
            "enable_sound_effects": True,  # 是否启用音效
            "sound_start_freq": 800,  # 开始录音音效频率(Hz)
            "sound_start_duration": 150,  # 开始录音音效持续时间(毫秒)
            "sound_stop_freq": 400,  # 停止录音音效频率(Hz)
            "sound_stop_duration": 200,  # 停止录音音效持续时间(毫秒)
            "use_wpf_overlay": False,  # 是否使用WPF悬浮窗口
            "use_modern_widget": True,  # 是否使用现代化悬浮窗口
            "use_enhanced_sounds": True,  # 是否使用增强版音效
            "start_sound_file": "",  # 自定义开始录音音效文件路径
            "stop_sound_file": "",  # 自定义停止录音音效文件路径
            "overlay_opacity": 0.95,  # 悬浮窗口透明度
            "overlay_position": "bottom-center",  # 悬浮窗口位置
            "overlay_size": "normal",  # 悬浮窗口大小 (small, normal, large)
            "auto_paste_to_cursor": True,      # 是否自动输出到光标位置
            "paste_delay_ms": 200,             # 粘贴延迟（毫秒）
            "output_method": "paste",          # 输出方法: "paste" 或 "typewrite"
            "typing_speed": 0.01               # 打字速度（秒/字符）
        }

        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    for key, value in default_config.items():
                        if key not in config:
                            config[key] = value
                    return config
            else:
                return default_config
        except Exception as e:
            print(f"加载配置文件失败: {e}")
            return default_config

    def audio_callback(self, indata, frames, time_info, status):
        """音频录制回调函数"""
        if self.is_recording:
            self.frames.append(indata.copy())

    def start_recording(self):
        """开始录音"""
        if self.is_recording:
            return

        self.is_recording = True
        self.frames = []
        self.recording_start_time = time.time()

        # 播放开始录音音效（异步，避免阻塞）
        self.sound_player.play_start_sound_async()

        # 更新悬浮窗口状态（线程安全）
        if self.floating_widget:
            self.floating_widget.set_recording(True)

        # 在单独的线程中进行录音，避免阻塞主线程
        self.recording_thread = threading.Thread(target=self._recording_worker, daemon=True)
        self.recording_thread.start()

    def _recording_worker(self):
        """录音工作线程"""
        try:
            # 显示开始录音通知
            # notify(
            #     title="语音转文本",
            #     message="开始录音，请说话...",
            #     timeout=2
            # )

            # 开始音频录制
            with sd.InputStream(
                callback=self.audio_callback,
                channels=self.channels,
                samplerate=self.rate,
                dtype=self.format
            ) as stream:

                # 录音循环 - 定期检查状态
                while self.is_recording:
                    time.sleep(0.1)  # 100ms检查一次

                    # 检查是否超过最大录音时间
                    if time.time() - self.recording_start_time > self.max_recording_time:
                        # 在主线程中调用stop_recording
                        threading.Thread(target=self.stop_recording, daemon=True).start()
                        break

        except Exception as e:
            # notify(
            #     title="录音错误",
            #     message=f"录音失败: {str(e)}",
            #     timeout=3
            # )
            self.is_recording = False
            # 恢复悬浮窗口状态
            if self.floating_widget:
                self.floating_widget.set_recording(False)

    def stop_recording(self):
        """停止录音"""
        if not self.is_recording:
            return

        self.is_recording = False

        # 等待录音线程结束
        if self.recording_thread and self.recording_thread.is_alive():
            self.recording_thread.join(timeout=2.0)  # 最多等待2秒

        # 播放停止录音音效（异步，避免阻塞）
        self.sound_player.play_stop_sound_async()

        # 更新悬浮窗口状态（线程安全）
        if self.floating_widget:
            self.floating_widget.set_recording(False)

        if self.frames:
            # notify(
            #     title="语音转文本",
            #     message="录音结束，正在转换...",
            #     timeout=2
            # )
            # 保存音频文件并转换
            self.save_audio_file()
            self.convert_audio_to_text()
        else:
            # notify(
            #     title="语音转文本",
            #     message="录音失败，没有捕获到音频",
            #     timeout=2
            # )
            pass

    def save_audio_file(self):
        """保存音频文件"""
        try:
            # 创建临时文件
            with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as temp_file:
                self.audio_filename = temp_file.name

            # 将录制的音频数据转换为numpy数组
            if self.frames:
                audio_data = np.concatenate(self.frames, axis=0)

                # 保存为WAV文件
                with wave.open(self.audio_filename, 'wb') as wf:
                    wf.setnchannels(self.channels)
                    wf.setsampwidth(2)  # 16-bit = 2 bytes
                    wf.setframerate(self.rate)
                    wf.writeframes(audio_data.tobytes())

        except Exception as e:
            pass

    def output_to_cursor(self, text):
        """将文本输出到当前光标位置"""
        if not self.config.get('auto_paste_to_cursor', True):
            return False

        try:
            # 获取配置参数
            delay_ms = self.config.get('paste_delay_ms', 200)
            output_method = self.config.get('output_method', 'paste')
            typing_speed = self.config.get('typing_speed', 0.01)

            # 延迟一点时间确保应用切换完成
            delay_seconds = delay_ms / 1000.0
            time.sleep(delay_seconds)

            if output_method == 'paste':
                # 方法A：复制到剪贴板 + 模拟粘贴
                pyperclip.copy(text)
                time.sleep(0.1)  # 确保剪贴板更新
                pyautogui.hotkey('ctrl', 'v')
            else:
                # 方法B：直接键盘输入
                pyautogui.typewrite(text, interval=typing_speed)

            return True

        except Exception as e:
            # notify(
            #     title="输出失败",
            #     message=f"无法自动输出到光标位置: {str(e)}",
            #     timeout=2
            # )
            # 失败时只保留剪贴板功能，不影响主要功能
            return False

    def convert_audio_to_text(self):
        """转换音频为文本"""
        # 防止重复调用
        if self.converting:
            return

        self.converting = True
        if not self.audio_filename or not os.path.exists(self.audio_filename):
            # notify(
            #     title="语音转文本",
            #     message="音频文件不存在，转换失败",
            #     timeout=2
            # )
            return

        try:
            # 使用语音识别API
            text, confidence = self.speech_api.recognize_speech(self.audio_filename)

            if text:
                # 记录统计数据
                self.stats_manager.record_conversion(len(text))

                # 输出到当前光标位置（该方法内部会处理剪贴板复制）
                self.output_to_cursor(text)

                # notify(
                #     title="语音转文本",
                #     message=f"已输出: {text[:50]}{'...' if len(text) > 50 else ''}",
                #     timeout=3
                # )
            else:
                # notify(
                #     title="语音转文本",
                #     message="未识别到语音内容",
                #     timeout=2
                # )
                pass

        except Exception as e:
            # notify(
            #     title="转换错误",
            #     message=f"转换失败: {str(e)}",
            #     timeout=3
            # )
            pass
        finally:
            # 清理临时文件
            if self.audio_filename and os.path.exists(self.audio_filename):
                try:
                    os.remove(self.audio_filename)
                except:
                    pass
                self.audio_filename = None

            # 确保转换标志被重置
            self.converting = False

    def create_tray_icon(self):
        """创建系统托盘图标"""
        # 创建图标（使用简单的PIL图像）
        width = 64
        height = 64

        # 创建一个简单的麦克风图标
        image = Image.new('RGBA', (width, height), (0, 0, 0, 0))

        # 绘制简单的麦克风图标
        from PIL import ImageDraw
        draw = ImageDraw.Draw(image)

        # 外圆
        draw.ellipse([16, 16, 48, 48], outline=(0, 120, 215, 255), width=3)
        # 麦克风中心
        draw.ellipse([24, 24, 40, 40], fill=(0, 120, 215, 255))
        # 麦克风底部
        draw.rectangle([28, 48, 36, 52], fill=(0, 120, 215, 255))
        # 支架
        draw.rectangle([30, 52, 34, 56], fill=(0, 120, 215, 255))

        # 创建托盘菜单
        menu = pystray.Menu(
            pystray.MenuItem(f"开始录音 (长按{self.hotkey_friendly_name})", self.start_recording, default=True),
            pystray.MenuItem("停止录音", self.stop_recording),
            pystray.MenuItem("测试音频", self.test_audio),
            pystray.MenuItem("设置", self.show_settings),
            pystray.MenuItem("退出", self.quit_app)
        )

        # 创建托盘图标
        self.tray_icon = pystray.Icon(
            "voice_to_text",
            image,
            "语音转文本",
            menu
        )

    def test_audio(self):
        """测试音频录制功能"""
        try:
            duration = 3  # 3秒测试
            sample_rate = 16000
            channels = 1

            # notify(
            #     title="音频测试",
            #     message=f"开始测试录音 ({duration}秒)...",
            #     timeout=2
            # )

            # 录制测试音频
            recording = sd.rec(int(duration * sample_rate),
                              samplerate=sample_rate,
                              channels=channels,
                              dtype=np.int16)
            sd.wait()

            # notify(
            #     title="音频测试",
            #     message=f"测试完成！录制了 {len(recording)} 个音频样本",
            #     timeout=2
            # )
            pass

        except Exception as e:
            # notify(
            #     title="音频测试失败",
            #     message=f"测试失败: {str(e)}",
            #     timeout=3
            # )
            pass

    def show_settings(self):
        """显示设置页面"""
        if not self.settings_server:
            # 启动设置服务器
            self.settings_server = create_settings_server(
                port=self.settings_server_port,
                main_app=self
            )
            if self.settings_server.start_server():
                # 打开浏览器
                self.settings_server.open_browser()
                # notify(
                #     title="设置",
                #     message="正在打开设置页面...",
                #     timeout=2
                # )
            else:
                # notify(
                #     title="设置错误",
                #     message="无法启动设置服务器",
                #     timeout=3
                # )
                pass
        else:
            # 服务器已启动，直接打开浏览器
            self.settings_server.open_browser()

    def update_settings(self, settings):
        """更新应用设置"""
        try:
            # 更新配置
            if 'hotkey' in settings:
                old_hotkey = self.hotkey
                self.hotkey = settings['hotkey'].lower()
                self.is_combination_key = '+' in self.hotkey

                print(f"[设置更新] 热键从 '{old_hotkey}' 更改为 '{self.hotkey}'")

                # 重新初始化热键相关配置
                self.hotkey_keyboard_name = self.get_hotkey_keyboard_name()
                self.hotkey_friendly_name = self.get_hotkey_friendly_name()

                # 如果是组合键，初始化检测器
                if self.is_combination_key:
                    if self.hotkey in COMBINATION_KEYS:
                        self.combination_detector = CombinationKeyDetector(COMBINATION_KEYS[self.hotkey])
                        print(f"[设置更新] 初始化组合键检测器: {self.combination_detector.required_keys}")
                    else:
                        self.is_combination_key = False  # 回退到单键模式
                        print(f"[设置更新] 未知的组合键，回退到单键模式")

                # 重新设置热键监听器
                print(f"[设置更新] 重新设置热键监听器...")
                self.setup_hotkey_listeners()

                # 更新配置文件
                self.config['hotkey'] = settings['hotkey']
                print(f"[设置更新] 热键更新完成: {self.hotkey_friendly_name}")

            if 'api_key' in settings:
                self.config['api_key'] = settings['api_key']
                # 更新API配置
                self.speech_api.setup_api_config()

            if 'language' in settings:
                self.config['language'] = settings['language']
                # 更新API配置
                self.speech_api.setup_api_config()

            # 保存配置到文件
            self.save_config_to_file()

            return True
        except Exception as e:
            print(f"更新设置失败: {e}")
            return False

    def save_config_to_file(self):
        """保存配置到文件"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存配置文件失败: {e}")

    def quit_app(self):
        """退出应用"""
        # 关闭设置服务器
        if self.settings_server:
            self.settings_server.stop_server()

        # 关闭悬浮窗口
        if self.floating_widget:
            if WPF_AVAILABLE and hasattr(self.floating_widget, 'close'):
                self.floating_widget.close()
            else:
                self.floating_widget.close()
        if self.tray_icon:
            self.tray_icon.stop()
        sys.exit(0)

    def on_hotkey_press(self, event):
        """热键按下事件"""
        # 如果是组合键模式，不应该进入这里
        if self.is_combination_key:
            return

        if not self.hotkey_pressed and not self.is_recording:
            self.hotkey_pressed = True
            self.start_recording()

    def on_combination_key_press(self, event):
        """组合键按下事件"""
        if not self.combination_detector:
            return

        key_name = event.name if hasattr(event, 'name') else str(event)
        original_key_name = key_name  # 保存原始键名用于调试

        # 标准化键名 - 改进的映射逻辑
        key_name_lower = key_name.lower()
        
        # Win键的特殊处理 - 只有当组合键中需要'win'时才映射
        if 'win' in self.combination_detector.required_keys:
            if 'windows' in key_name_lower or key_name_lower == 'win' or 'meta' in key_name_lower:
                key_name = 'win'
        
        # Alt键的智能映射
        if key_name_lower in ['left alt', 'alt gr']:
            key_name = 'left alt'
        elif key_name_lower == 'right alt':
            key_name = 'right alt'
        elif key_name_lower == 'alt':
            # 智能映射：如果组合键需要特定的Alt键，则映射到该键
            if 'left alt' in self.combination_detector.required_keys:
                key_name = 'left alt'
            elif 'right alt' in self.combination_detector.required_keys:
                key_name = 'right alt'
            elif 'alt' in self.combination_detector.required_keys:
                key_name = 'alt'
            else:
                # 如果组合键不需要任何Alt键，保持原样
                pass
        
        # Ctrl键的智能映射
        if key_name_lower in ['left ctrl', 'left control']:
            key_name = 'left ctrl'
        elif key_name_lower in ['right ctrl', 'right control']:
            key_name = 'right ctrl'
        elif key_name_lower in ['ctrl', 'control']:
            # 智能映射：如果组合键需要特定的Ctrl键，则映射到该键
            if 'left ctrl' in self.combination_detector.required_keys:
                key_name = 'left ctrl'
            elif 'right ctrl' in self.combination_detector.required_keys:
                key_name = 'right ctrl'
            elif 'ctrl' in self.combination_detector.required_keys:
                key_name = 'ctrl'
        
        # 调试输出
        print(f"[组合键] 按键按下: {original_key_name} -> {key_name}, 需要的键: {self.combination_detector.required_keys}")

        # 只有按键在组合中才处理
        if not self.combination_detector.is_key_in_combination(key_name):
            print(f"[组合键] 按键 '{key_name}' 不在组合中，忽略")
            return

        # 检查是否已经处理过这个按键状态
        if key_name in self.combination_detector.pressed_keys:
            print(f"[组合键] 按键 '{key_name}' 已经在按下状态")
            return

        self.combination_detector.on_key_press(key_name)
        print(f"[组合键] 当前按下的键: {self.combination_detector.pressed_keys}")

        # 关键修复：只有在所有必需键都被按下时才触发录音
        if (self.combination_detector.is_combination_active() and
            not self.is_recording and
            not self.hotkey_pressed and
            len(self.combination_detector.pressed_keys) == len(self.combination_detector.required_keys)):

            print(f"[组合键] 组合键激活！开始录音")
            self.hotkey_pressed = True
            self.start_recording()
        else:
            print(f"[组合键] 组合键未完全激活 - 激活:{self.combination_detector.is_combination_active()}, 录音中:{self.is_recording}, 热键按下:{self.hotkey_pressed}")

    def on_combination_key_release(self, event):
        """组合键释放事件"""
        if not self.combination_detector:
            return

        key_name = event.name if hasattr(event, 'name') else str(event)
        original_key_name = key_name  # 保存原始键名
        
        # 标准化键名 - 与按下事件保持一致
        key_name_lower = key_name.lower()
        
        # Win键的特殊处理
        if 'win' in self.combination_detector.required_keys:
            if 'windows' in key_name_lower or key_name_lower == 'win' or 'meta' in key_name_lower:
                key_name = 'win'
        
        # Alt键的智能映射（与按下事件一致）
        if key_name_lower in ['left alt', 'alt gr']:
            key_name = 'left alt'
        elif key_name_lower == 'right alt':
            key_name = 'right alt'
        elif key_name_lower == 'alt':
            # 智能映射：如果组合键需要特定的Alt键，则映射到该键
            if 'left alt' in self.combination_detector.required_keys:
                key_name = 'left alt'
            elif 'right alt' in self.combination_detector.required_keys:
                key_name = 'right alt'
            elif 'alt' in self.combination_detector.required_keys:
                key_name = 'alt'
        
        # Ctrl键的智能映射（与按下事件一致）
        if key_name_lower in ['left ctrl', 'left control']:
            key_name = 'left ctrl'
        elif key_name_lower in ['right ctrl', 'right control']:
            key_name = 'right ctrl'
        elif key_name_lower in ['ctrl', 'control']:
            # 智能映射：如果组合键需要特定的Ctrl键，则映射到该键
            if 'left ctrl' in self.combination_detector.required_keys:
                key_name = 'left ctrl'
            elif 'right ctrl' in self.combination_detector.required_keys:
                key_name = 'right ctrl'
            elif 'ctrl' in self.combination_detector.required_keys:
                key_name = 'ctrl'
        
        print(f"[组合键] 按键释放: {original_key_name} -> {key_name}")

        # 只有按键在组合中才处理
        if not self.combination_detector.is_key_in_combination(key_name):
            print(f"[组合键] 释放的按键 '{key_name}' 不在组合中，忽略")
            return

        # 关键修复：无论是否正在录音，都要处理按键释放，防止状态残留
        was_active = self.combination_detector.is_combination_active()

        # 只有在按键实际处于按下状态时才处理释放
        if key_name in self.combination_detector.pressed_keys:
            self.combination_detector.on_key_release(key_name)
            print(f"[组合键] 释放后剩余按键: {self.combination_detector.pressed_keys}")
        else:
            print(f"[组合键] 按键 '{key_name}' 不在按下状态中")
            return

        # 检查是否在录音中且按下了组合键
        if self.hotkey_pressed and self.is_recording:
            # 如果组合键不再激活，停止录音
            if not self.combination_detector.is_combination_active() and was_active:
                print(f"[组合键] 组合键释放，停止录音")
                self.hotkey_pressed = False
                self.stop_recording()
        else:
            # 不在录音状态时，也要检查是否需要重置热键状态
            if not self.combination_detector.is_combination_active():
                self.hotkey_pressed = False
                # 添加额外的录音状态检查
                if self.is_recording:
                    print(f"[组合键] 异常状态：组合键未激活但仍在录音，强制停止")
                    self.stop_recording()

        # 特殊处理：Win键释放时的额外检查
        if key_name == 'win' and self.combination_detector.is_key_in_combination('win'):
            # 如果Win键释放后状态仍然异常，强制清理
            if 'win' in self.combination_detector.pressed_keys:
                self.combination_detector.pressed_keys.discard('win')
                print(f"[组合键] 强制清理Win键状态")

    def on_hotkey_release(self, event):
        """热键释放事件"""
        if self.hotkey_pressed and self.is_recording:
            self.hotkey_pressed = False
            self.stop_recording()

    def get_hotkey_keyboard_name(self):
        """获取用于keyboard库的热键名称"""
        if self.is_combination_key:
            # 组合键不应该有单个键名
            return None
        else:
            return HOTKEY_MAPPING.get(self.hotkey, 'f1')

    def get_hotkey_friendly_name(self):
        """获取用户友好的热键名称"""
        if self.is_combination_key and self.hotkey in COMBINATION_KEYS:
            return COMBINATION_KEYS[self.hotkey]['name']
        elif self.is_combination_key:
            # 自定义组合键
            keys = self.hotkey.split('+')
            friendly_parts = []
            for key in keys:
                friendly_parts.append(HOTKEY_FRIENDLY_NAMES.get(key, key.upper()))
            return '+'.join(friendly_parts)
        else:
            friendly_name = HOTKEY_FRIENDLY_NAMES.get(self.hotkey, self.hotkey.upper())
            return friendly_name

    def cleanup_all_hotkey_listeners(self):
        """完全清理所有热键监听器和监控线程"""
        try:
            # 清理keyboard库的所有监听器
            keyboard.unhook_all()
        except Exception as e:
            print(f"[清理] 清理keyboard监听器时出错: {e}")

        # 停止所有监控线程
        self.hotkey_enabled = False  # 通知所有监控线程停止

        # 等待监控线程结束
        threads_to_stop = [
            ('Fn键监控', self.fn_monitor_thread),
            ('Alt键监控', self.alt_monitor_thread),
            ('Ctrl键监控', self.ctrl_monitor_thread)
        ]

        for thread_name, thread in threads_to_stop:
            if thread and thread.is_alive():
                try:
                    thread.join(timeout=2.0)  # 最多等待2秒
                    if thread.is_alive():
                        print(f"[清理] {thread_name}线程未能在超时时间内停止")
                    else:
                        print(f"[清理] {thread_name}线程已停止")
                except Exception as e:
                    print(f"[清理] 停止{thread_name}线程时出错: {e}")

        # 重置线程变量
        self.fn_monitor_thread = None
        self.alt_monitor_thread = None
        self.ctrl_monitor_thread = None

        # 重新启用热键功能
        self.hotkey_enabled = True

        print("[清理] 所有热键监听器和监控线程已清理完成")

    def setup_hotkey_listeners(self):
        """设置热键监听器"""
        # 完全清理所有旧的监听器和监控线程
        self.cleanup_all_hotkey_listeners()

        # 特殊处理Fn键 - 提供警告
        if self.hotkey == 'fn':
            notify(
                title="Fn键提示",
                message="注意：Fn键是硬件级别按键，可能无法被检测。建议使用F1-F12或其他组合键",
                timeout=5
            )
            print("[警告] Fn键检测可能不稳定，建议使用F1-F12或其他组合键")

        try:
            if self.is_combination_key and self.combination_detector:
                # 组合键监听 - 监听所有相关按键
                for key in self.combination_detector.required_keys:
                    keyboard_name = HOTKEY_MAPPING.get(key, key)
                    try:
                        keyboard.on_press_key(keyboard_name, self.on_combination_key_press)
                        keyboard.on_release_key(keyboard_name, self.on_combination_key_release)
                    except Exception as key_error:
                        # 尝试使用原始键名
                        try:
                            keyboard.on_press_key(key, self.on_combination_key_press)
                            keyboard.on_release_key(key, self.on_combination_key_release)
                        except Exception as original_error:
                            pass
            elif not self.is_combination_key and self.hotkey_keyboard_name:
                # 只有非组合键且有有效键名时才设置单键监听
                # 特殊处理Fn键 - 使用Windows API后备方案
                if self.hotkey == 'fn':
                    print("[信息] 使用Windows API后备方案检测Fn键")
                    # 启动后台线程检测Fn键状态
                    self.start_fn_key_monitoring()
                else:
                    # 特殊处理左右Alt键 - 使用Windows API后备方案
                    if self.hotkey in ['left alt', 'right alt']:
                        print(f"[信息] 使用Windows API后备方案检测{self.hotkey_friendly_name}")
                        # 启动后台线程检测特定Alt键状态
                        self.start_specific_alt_monitoring(self.hotkey)
                    # 特殊处理左右Ctrl键 - 使用Windows API后备方案
                    elif self.hotkey in ['left ctrl', 'right ctrl']:
                        print(f"[信息] 使用Windows API后备方案检测{self.hotkey_friendly_name}")
                        # 启动后台线程检测特定Ctrl键状态
                        self.start_specific_ctrl_monitoring(self.hotkey)
                    else:
                        keyboard.on_press_key(self.hotkey_keyboard_name, self.on_hotkey_press)
                        keyboard.on_release_key(self.hotkey_keyboard_name, self.on_hotkey_release)
            return True
        except Exception as e:
            notify(
                title="热键设置失败",
                message=f"无法设置{self.hotkey_friendly_name}键: {str(e)}，请使用托盘菜单操作",
                timeout=3
            )
            return False

    def start_specific_alt_monitoring(self, target_alt_key):
        """启动特定Alt键监控（左Alt或右Alt专用）"""
        def specific_alt_monitor():
            """后台监控线程 - 专门针对左Alt或右Alt"""
            print(f"[Alt键监控] 启动{self.hotkey_friendly_name}专用检测线程")
            target_vk = VK_LMENU if target_alt_key == 'left alt' else VK_RMENU
            alt_pressed = False

            while self.hotkey_enabled:
                try:
                    # 仅检测目标Alt键，不检测通用Alt键
                    target_pressed = user32.GetAsyncKeyState(target_vk) & 0x8000

                    if target_pressed and not alt_pressed and not self.is_recording:
                        # 目标Alt键被按下，开始录音
                        print(f"[Alt键监控] 检测到{self.hotkey_friendly_name}按下")
                        self.on_hotkey_press(None)
                        alt_pressed = True
                    elif not target_pressed and alt_pressed and self.is_recording:
                        # 目标Alt键被释放，停止录音
                        print(f"[Alt键监控] 检测到{self.hotkey_friendly_name}释放")
                        self.on_hotkey_release(None)
                        alt_pressed = False

                    time.sleep(0.05)  # 20Hz检测频率

                except Exception as e:
                    print(f"[Alt键监控] 错误: {e}")
                    if self.hotkey_enabled:  # 只有在仍然启用时才睡眠
                        time.sleep(0.1)

        print(f"[Alt键监控] {self.hotkey_friendly_name}监控线程已停止")

        # 启动后台监控线程
        self.alt_monitor_thread = threading.Thread(target=specific_alt_monitor, daemon=True)
        self.alt_monitor_thread.start()
        print(f"[Alt键监控] {self.hotkey_friendly_name}专用监控线程已启动")

    def start_specific_ctrl_monitoring(self, target_ctrl_key):
        """启动特定Ctrl键监控（左Ctrl或右Ctrl专用）"""
        def specific_ctrl_monitor():
            """后台监控线程 - 专门针对左Ctrl或右Ctrl"""
            print(f"[Ctrl键监控] 启动{self.hotkey_friendly_name}专用检测线程")
            target_vk = VK_LCONTROL if target_ctrl_key == 'left ctrl' else VK_RCONTROL
            ctrl_pressed = False

            while self.hotkey_enabled:
                try:
                    # 仅检测目标Ctrl键，不检测通用Ctrl键
                    target_pressed = user32.GetAsyncKeyState(target_vk) & 0x8000

                    if target_pressed and not ctrl_pressed and not self.is_recording:
                        # 目标Ctrl键被按下，开始录音
                        print(f"[Ctrl键监控] 检测到{self.hotkey_friendly_name}按下")
                        self.on_hotkey_press(None)
                        ctrl_pressed = True
                    elif not target_pressed and ctrl_pressed and self.is_recording:
                        # 目标Ctrl键被释放，停止录音
                        print(f"[Ctrl键监控] 检测到{self.hotkey_friendly_name}释放")
                        self.on_hotkey_release(None)
                        ctrl_pressed = False

                    time.sleep(0.05)  # 20Hz检测频率

                except Exception as e:
                    print(f"[Ctrl键监控] 错误: {e}")
                    if self.hotkey_enabled:  # 只有在仍然启用时才睡眠
                        time.sleep(0.1)

        print(f"[Ctrl键监控] {self.hotkey_friendly_name}监控线程已停止")

        # 启动后台监控线程
        self.ctrl_monitor_thread = threading.Thread(target=specific_ctrl_monitor, daemon=True)
        self.ctrl_monitor_thread.start()
        print(f"[Ctrl键监控] {self.hotkey_friendly_name}专用监控线程已启动")

    def start_fn_key_monitoring(self):
        """启动Fn键监控（后备方案）"""
        def fn_key_monitor():
            """后台监控线程"""
            print("[Fn键监控] 启动Fn键检测线程")
            fn_pressed = False

            while self.hotkey_enabled:
                try:
                    # 使用Windows API检测Fn键
                    current_keys = get_real_keyboard_state()
                    fn_currently_pressed = 'fn' in current_keys

                    if fn_currently_pressed and not fn_pressed and not self.is_recording:
                        # Fn键被按下，开始录音
                        print("[Fn键监控] 检测到Fn键按下")
                        self.on_hotkey_press(None)
                        fn_pressed = True
                    elif not fn_currently_pressed and fn_pressed and self.is_recording:
                        # Fn键被释放，停止录音
                        print("[Fn键监控] 检测到Fn键释放")
                        self.on_hotkey_release(None)
                        fn_pressed = False

                    time.sleep(0.05)  # 20Hz检测频率

                except Exception as e:
                    print(f"[Fn键监控] 错误: {e}")
                    time.sleep(0.1)

        # 启动后台监控线程
        self.fn_monitor_thread = threading.Thread(target=fn_key_monitor, daemon=True)
        self.fn_monitor_thread.start()
        print("[Fn键监控] 监控线程已启动")

    def run(self):
        """运行应用"""
        # 显示配置调试信息
        print(f"[配置信息] 使用的热键: {self.hotkey} ({self.hotkey_friendly_name})")
        print(f"[配置信息] 是否为组合键: {self.is_combination_key}")
        if self.is_combination_key and self.combination_detector:
            print(f"[配置信息] 组合键详情: {self.combination_detector.required_keys}")

        # 显示启动通知
        notify(
            title="语音转文本",
            message=f"应用已启动，长按{self.hotkey_friendly_name}开始录音，松开后停止",
            timeout=3
        )

        # 设置热键监听（长按录音）
        self.setup_hotkey_listeners()

        # 创建悬浮窗口（必须在主线程中）
        # 优先级：现代化悬浮窗口 > WPF > 原有悬浮窗口
        if self.config.get('use_modern_widget', False):
            # 直接尝试导入，不依赖全局变量
            try:
                from modern_floating_widget import ModernFloatingWidget, create_modern_floating_widget
                self.floating_widget = create_modern_floating_widget()
            except Exception as e:
                self.floating_widget = create_floating_widget()

        elif self.config.get('use_wpf_overlay', False):
            if try_import_wpf() and WPF_AVAILABLE:
                try:
                    self.floating_widget = create_wpf_overlay()
                except Exception as e:
                    self.floating_widget = create_floating_widget()
            else:
                self.floating_widget = create_floating_widget()
        else:
            self.floating_widget = create_floating_widget()

        # 启动设置服务器并自动打开设置页面
        if not self.settings_server:
            self.settings_server = create_settings_server(
                port=self.settings_server_port,
                main_app=self
            )
            if self.settings_server.start_server():
                print("[设置服务器] 服务器已启动")
                # 自动打开设置页面
                import threading
                threading.Timer(1.0, self.settings_server.open_browser).start()
            else:
                print("[设置服务器] 启动失败")
        
        # 运行托盘图标（这会阻塞主线程）
        self.tray_icon.run()

if __name__ == "__main__":
    # 导入tkinter（必须在主线程中导入）
    import tkinter as tk
    from tkinter import font

    # 检查是否需要运行首次配置向导
    try:
        from first_run_wizard import check_need_wizard, FirstRunWizard
        
        # 检查命令行参数
        if '--first-run' in sys.argv or check_need_wizard():
            print("首次运行或配置缺失，启动配置向导...")
            wizard = FirstRunWizard()
            wizard.run()
            
            # 向导完成后，检查配置是否已保存
            if not check_need_wizard():
                print("配置完成，启动应用...")
            else:
                print("配置未完成，退出应用")
                sys.exit(0)
    except ImportError as e:
        print(f"无法导入首次配置向导: {e}")
        print("将使用现有配置或默认配置启动...")
    except Exception as e:
        print(f"首次配置向导出错: {e}")
        print("将使用现有配置或默认配置启动...")

    app = VoiceToTextTrayApp()
    app.run()