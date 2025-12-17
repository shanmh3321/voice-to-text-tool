import json
import threading
import webbrowser
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import os
import sys

class SettingsHandler(BaseHTTPRequestHandler):
    def __init__(self, *args, main_app=None, **kwargs):
        self.main_app = main_app
        super().__init__(*args, **kwargs)

    def do_GET(self):
        """处理GET请求"""
        parsed_path = urlparse(self.path)

        if parsed_path.path == '/':
            # 返回设置页面
            self.serve_file('settings.html', 'text/html')
        elif parsed_path.path == '/api/settings':
            # 返回当前设置
            self.handle_get_settings()
        elif parsed_path.path == '/api/statistics':
            # 返回统计数据
            self.handle_get_statistics()
        else:
            # 404 Not Found
            self.send_error(404)

    def do_POST(self):
        """处理POST请求"""
        parsed_path = urlparse(self.path)

        if parsed_path.path == '/api/settings':
            # 保存设置
            self.handle_save_settings()
        else:
            # 404 Not Found
            self.send_error(404)

    def get_resource_path(self, relative_path):
        """获取资源文件绝对路径"""
        if getattr(sys, 'frozen', False):
            # PyInstaller 打包环境
            if hasattr(sys, '_MEIPASS'):
                # 静态资源在 _internal 目录
                return os.path.join(sys._MEIPASS, relative_path)
            else:
                return os.path.join(os.path.dirname(sys.executable), relative_path)
        return os.path.join(os.path.abspath("."), relative_path)

    def get_config_path(self):
        """获取配置文件路径"""
        if getattr(sys, 'frozen', False):
            # 打包环境：配置文件在可执行文件同级目录
            return os.path.join(os.path.dirname(sys.executable), "config.json")
        # 开发环境
        return "config.json"

    def serve_file(self, filename, content_type):
        """提供静态文件"""
        try:
            # 获取文件完整路径
            file_path = self.get_resource_path(filename)
            
            with open(file_path, 'rb') as f:
                content = f.read()

            self.send_response(200)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(content)))
            self.end_headers()
            self.wfile.write(content)
        except FileNotFoundError:
            print(f"[设置服务器] 文件未找到: {filename}")
            self.send_error(404)

    def handle_get_settings(self):
        """处理获取设置的请求"""
        try:
            if self.main_app:
                settings = {
                    'hotkey': self.main_app.hotkey,
                    'api_key': self.main_app.config.get('api_key', ''),
                    'language': self.main_app.config.get('language', 'zh')
                }
            else:
                # 从配置文件读取
                settings = self.load_config_from_file()

            self.send_json_response(settings)
        except Exception as e:
            self.send_error(500, str(e))

    def handle_save_settings(self):
        """处理保存设置的请求"""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            settings = json.loads(post_data.decode('utf-8'))

            if self.main_app:
                # 更新主程序的设置
                success = self.main_app.update_settings(settings)
                if not success:
                    # update_settings返回False表示失败
                    self.send_json_response({'success': False, 'error': '更新设置失败，请查看控制台日志'})
                    return
            else:
                # 直接保存到配置文件
                self.save_config_to_file(settings)

            self.send_json_response({'success': True})
        except Exception as e:
            print(f"[设置服务器] 保存设置错误: {e}")
            import traceback
            traceback.print_exc()
            self.send_json_response({'success': False, 'error': str(e)})

    def handle_get_statistics(self):
        """处理获取统计数据的请求"""
        try:
            if self.main_app and hasattr(self.main_app, 'stats_manager'):
                stats = self.main_app.stats_manager.get_week_statistics()
            else:
                # 创建临时统计管理器
                from statistics_manager import StatisticsManager
                temp_stats = StatisticsManager()
                stats = temp_stats.get_week_statistics()

            self.send_json_response(stats)
        except Exception as e:
            self.send_error(500, str(e))

    def load_config_from_file(self):
        """从配置文件加载设置"""
        config_file = self.get_config_path()
        default_config = {
            'hotkey': 'f1',
            'api_key': '',
            'language': 'zh'
        }

        try:
            if os.path.exists(config_file):
                with open(config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    return {
                        'hotkey': config.get('hotkey', default_config['hotkey']),
                        'api_key': config.get('api_key', default_config['api_key']),
                        'language': config.get('language', default_config['language'])
                    }
            else:
                return default_config
        except Exception:
            return default_config

    def save_config_to_file(self, settings):
        """保存设置到配置文件"""
        config_file = self.get_config_path()

        try:
            # 读取现有配置
            if os.path.exists(config_file):
                with open(config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
            else:
                config = {}

            # 更新配置
            config['hotkey'] = settings.get('hotkey', 'f1')
            config['api_key'] = settings.get('api_key', '')
            config['language'] = settings.get('language', 'zh')

            # 保存配置
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
        except Exception as e:
            raise Exception(f"保存配置失败: {e}")

    def send_json_response(self, data):
        """发送JSON响应"""
        json_data = json.dumps(data, ensure_ascii=False)
        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(json_data.encode('utf-8'))))
        self.end_headers()
        self.wfile.write(json_data.encode('utf-8'))

    def log_message(self, format, *args):
        """重写日志方法，减少控制台输出"""
        pass

class SettingsServer:
    """设置页面服务器"""

    def __init__(self, port=8080, main_app=None):
        self.port = port
        self.main_app = main_app
        self.server = None
        self.server_thread = None

    def start_server(self):
        """启动服务器"""
        try:
            # 创建自定义请求处理器
            def handler(*args, **kwargs):
                return SettingsHandler(*args, main_app=self.main_app, **kwargs)

            self.server = HTTPServer(('localhost', self.port), handler)
            self.server_thread = threading.Thread(target=self.server.serve_forever, daemon=True)
            self.server_thread.start()

            print(f"[设置服务器] 服务器已启动在 http://localhost:{self.port}")
            return True
        except Exception as e:
            print(f"[设置服务器] 启动失败: {e}")
            return False

    def stop_server(self):
        """停止服务器"""
        if self.server:
            self.server.shutdown()
            self.server.server_close()
            if self.server_thread:
                self.server_thread.join(timeout=5)
            print("[设置服务器] 服务器已停止")

    def open_browser(self):
        """打开浏览器访问设置页面"""
        try:
            webbrowser.open(f'http://localhost:{self.port}')
        except Exception as e:
            print(f"[设置服务器] 打开浏览器失败: {e}")

def create_settings_server(port=8080, main_app=None):
    """创建设置服务器实例"""
    return SettingsServer(port, main_app)

if __name__ == '__main__':
    # 独立运行设置服务器
    server = create_settings_server()
    if server.start_server():
        print("设置服务器已启动，按 Ctrl+C 停止")
        try:
            server.open_browser()
            while True:
                import time
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n正在停止服务器...")
            server.stop_server()
    else:
        print("启动设置服务器失败")