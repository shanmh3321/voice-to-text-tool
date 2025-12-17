"""
首次运行配置向导
First Run Configuration Wizard
"""
import os
import sys
import json
import tkinter as tk
from tkinter import ttk, messagebox
import webbrowser


def get_app_directory():
    """获取应用程序目录（兼容 PyInstaller 打包环境）"""
    if getattr(sys, 'frozen', False):
        # 如果是打包后的可执行文件
        # 使用可执行文件所在目录
        return os.path.dirname(sys.executable)
    else:
        # 如果是开发环境
        return os.path.dirname(os.path.abspath(__file__))


class FirstRunWizard:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("语音转文本 - 首次配置向导")
        self.root.geometry("650x600")  # 增加窗口高度，确保所有内容可见
        self.root.resizable(False, False)
        
        # 居中显示窗口
        self.center_window()
        
        # 配置文件路径 - 使用应用程序目录
        app_dir = get_app_directory()
        self.config_file = os.path.join(app_dir, "config.json")
        
        # 显示配置文件路径（调试用）
        print(f"[首次配置] 配置文件路径: {self.config_file}")
        print(f"[首次配置] 应用目录: {app_dir}")
        
        # API密钥
        self.api_key = tk.StringVar()
        
        # 创建界面
        self.create_widgets()
        
    def center_window(self):
        """将窗口居中显示"""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
        
    def create_widgets(self):
        """创建界面组件"""
        # 主框架
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        title_label = ttk.Label(
            main_frame,
            text="欢迎使用语音转文本工具",
            font=("Microsoft YaHei UI", 16, "bold")
        )
        title_label.pack(pady=(0, 20))
        
        # 说明文字
        info_text = """首次使用需要配置阿里云DashScope API密钥。

API密钥用于调用语音识别服务，请妥善保管。

如果您还没有API密钥，请点击下方按钮获取："""
        
        info_label = ttk.Label(
            main_frame,
            text=info_text,
            font=("Microsoft YaHei UI", 10),
            justify=tk.LEFT
        )
        info_label.pack(pady=(0, 10), anchor=tk.W)
        
        # 获取API密钥按钮
        get_key_frame = ttk.Frame(main_frame)
        get_key_frame.pack(pady=(0, 20), fill=tk.X)
        
        get_key_btn = ttk.Button(
            get_key_frame,
            text="🔗 获取API密钥 (打开阿里云DashScope)",
            command=self.open_dashscope_url
        )
        get_key_btn.pack(side=tk.LEFT)
        
        # API密钥输入区域
        key_frame = ttk.LabelFrame(main_frame, text="API密钥配置", padding="10")
        key_frame.pack(fill=tk.X, pady=(0, 20))
        
        ttk.Label(
            key_frame,
            text="请输入您的API密钥：",
            font=("Microsoft YaHei UI", 9)
        ).pack(anchor=tk.W, pady=(0, 5))
        
        api_key_entry = ttk.Entry(
            key_frame,
            textvariable=self.api_key,
            font=("Consolas", 10),
            width=50
        )
        api_key_entry.pack(fill=tk.X, pady=(0, 10))
        
        # 示例
        example_label = ttk.Label(
            key_frame,
            text="示例: sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
            font=("Microsoft YaHei UI", 8),
            foreground="gray"
        )
        example_label.pack(anchor=tk.W)
        
        # 高级设置（可选）
        advanced_frame = ttk.LabelFrame(main_frame, text="高级设置（可选）", padding="10")
        advanced_frame.pack(fill=tk.X, pady=(0, 20))
        
        # 热键设置
        hotkey_frame = ttk.Frame(advanced_frame)
        hotkey_frame.pack(fill=tk.X, pady=(0, 5))
        
        ttk.Label(
            hotkey_frame,
            text="录音热键：",
            font=("Microsoft YaHei UI", 9)
        ).pack(side=tk.LEFT, padx=(0, 10))
        
        self.hotkey_var = tk.StringVar(value="right alt")
        hotkey_combo = ttk.Combobox(
            hotkey_frame,
            textvariable=self.hotkey_var,
            values=["right alt", "left alt", "left ctrl", "right ctrl", "f1", "f2"],
            state="readonly",
            width=15
        )
        hotkey_combo.pack(side=tk.LEFT)
        
        # 提示信息
        hint_label = ttk.Label(
            main_frame,
            text="💡 提示：配置完成后，按住热键说话即可将语音转换为文字",
            font=("Microsoft YaHei UI", 9),
            foreground="#0066cc"
        )
        hint_label.pack(pady=(0, 20))
        
        # 按钮区域
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(10, 0))
        
        # 退出按钮
        exit_btn = ttk.Button(
            button_frame,
            text="退出",
            command=self.on_exit,
            width=12
        )
        exit_btn.pack(side=tk.LEFT)
        
        # 跳过按钮（稍后配置）
        skip_btn = ttk.Button(
            button_frame,
            text="稍后配置",
            command=self.on_skip,
            width=12
        )
        skip_btn.pack(side=tk.RIGHT, padx=(10, 0))
        
        # 完成按钮 - 移除 Accent.TButton 样式，使用普通样式
        finish_btn = ttk.Button(
            button_frame,
            text="完成配置并启动",
            command=self.on_finish,
            width=15
        )
        finish_btn.pack(side=tk.RIGHT)
        
    def open_dashscope_url(self):
        """打开DashScope网站"""
        webbrowser.open("https://dashscope.console.aliyun.com/apiKey")
        
    def validate_api_key(self, key):
        """验证API密钥格式"""
        if not key:
            return False, "API密钥不能为空"
        
        if not key.startswith("sk-"):
            return False, "API密钥格式错误，应以 'sk-' 开头"
        
        if len(key) < 20:
            return False, "API密钥长度不足"
        
        return True, "验证通过"
        
    def save_config(self, api_key, hotkey):
        """保存配置到文件"""
        config = {
            "api_key": api_key,
            "hotkey": hotkey,
            "language": "zh",
            "enable_lid": True,
            "enable_itn": False,
            "enable_sound_effects": True,
            "sound_start_freq": 800,
            "sound_start_duration": 150,
            "sound_stop_freq": 400,
            "sound_stop_duration": 200,
            "use_wpf_overlay": False,
            "use_modern_widget": True,
            "use_enhanced_sounds": True,
            "start_sound_file": "",
            "stop_sound_file": "",
            "overlay_opacity": 0.95,
            "overlay_position": "bottom-center",
            "overlay_size": "normal",
            "auto_paste_to_cursor": True,
            "paste_delay_ms": 200,
            "output_method": "paste",
            "typing_speed": 0.01
        }
        
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            messagebox.showerror("错误", f"保存配置失败：{str(e)}")
            return False
            
    def on_finish(self):
        """完成配置"""
        api_key = self.api_key.get().strip()
        
        # 验证API密钥
        valid, message = self.validate_api_key(api_key)
        if not valid:
            messagebox.showwarning("验证失败", message)
            return
        
        # 保存配置
        hotkey = self.hotkey_var.get()
        if self.save_config(api_key, hotkey):
            messagebox.showinfo(
                "配置成功",
                "配置已保存！\n\n应用将自动启动。\n按住热键说话即可使用语音转文字功能。"
            )
            self.root.quit()
            sys.exit(0)
            
    def on_skip(self):
        """跳过配置"""
        result = messagebox.askyesno(
            "确认",
            "跳过配置后需要手动编辑 config.json 文件。\n\n确定要跳过吗？"
        )
        if result:
            # 创建空配置文件
            self.save_config("", "right alt")
            self.root.quit()
            sys.exit(1)  # 返回1表示跳过配置
            
    def on_exit(self):
        """退出向导"""
        result = messagebox.askyesno(
            "确认退出",
            "确定要退出配置向导吗？\n\n退出后需要重新运行应用进行配置。"
        )
        if result:
            self.root.quit()
            sys.exit(1)
            
    def run(self):
        """运行向导"""
        self.root.mainloop()


def check_need_wizard():
    """检查是否需要运行配置向导"""
    # 使用应用程序目录
    app_dir = get_app_directory()
    config_file = os.path.join(app_dir, "config.json")
    
    print(f"[检查配置] 配置文件路径: {config_file}")
    
    # 配置文件不存在
    if not os.path.exists(config_file):
        print(f"[检查配置] 配置文件不存在")
        return True
    
    # 配置文件存在但API密钥为空
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
            api_key = config.get('api_key', '')
            if not api_key or api_key.strip() == '':
                print(f"[检查配置] API密钥为空")
                return True
    except Exception as e:
        print(f"[检查配置] 读取配置文件失败: {e}")
        return True
    
    print(f"[检查配置] 配置文件有效")
    return False


if __name__ == "__main__":
    if check_need_wizard():
        wizard = FirstRunWizard()
        wizard.run()
    else:
        print("配置文件已存在，无需运行向导")
