#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置管理器 - 支持多种配置源
支持从配置文件、环境变量等多种方式加载配置
"""

import os
import json
from pathlib import Path
from typing import Dict, Any, Optional

class ConfigManager:
    """配置管理器，支持配置文件和环境变量"""

    def __init__(self, config_file: str = "config.json", template_file: str = "config.example.json"):
        self.config_file = Path(config_file)
        self.template_file = Path(template_file)
        self.config = {}
        self._load_config()

    def _load_config(self):
        """加载配置，优先级：环境变量 > 配置文件 > 默认值"""
        # 1. 加载默认配置
        default_config = self._get_default_config()

        # 2. 从配置文件加载（如果存在）
        file_config = self._load_from_file()
        if file_config:
            default_config.update(file_config)

        # 3. 从环境变量加载（优先级最高）
        env_config = self._load_from_env()
        default_config.update(env_config)

        self.config = default_config

    def _get_default_config(self) -> Dict[str, Any]:
        """获取默认配置"""
        return {
            'hotkey': 'f1',
            'api_key': '',
            'language': 'zh',
            'output_method': 'paste',
            'start_sound': True,
            'end_sound': True,
            'sound_volume': 0.5,
            'statistics_enabled': True
        }

    def _load_from_file(self) -> Optional[Dict[str, Any]]:
        """从配置文件加载配置"""
        try:
            if self.config_file.exists():
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            elif self.template_file.exists():
                # 如果配置文件不存在但模板文件存在，复制模板文件
                import shutil
                shutil.copy2(self.template_file, self.config_file)
                print(f"[配置] 已从模板文件创建配置文件: {self.config_file}")
                return self._load_from_file()
        except Exception as e:
            print(f"[配置] 读取配置文件失败: {e}")

        return None

    def _load_from_env(self) -> Dict[str, Any]:
        """从环境变量加载配置"""
        env_config = {}

        # 支持的环境变量映射
        env_mappings = {
            'SPEECH_TO_TEXT_API_KEY': 'api_key',
            'SPEECH_TO_TEXT_HOTKEY': 'hotkey',
            'SPEECH_TO_TEXT_LANGUAGE': 'language',
            'SPEECH_TO_TEXT_OUTPUT_METHOD': 'output_method',
            'SPEECH_TO_TEXT_START_SOUND': ('start_sound', self._parse_bool),
            'SPEECH_TO_TEXT_END_SOUND': ('end_sound', self._parse_bool),
            'SPEECH_TO_TEXT_SOUND_VOLUME': ('sound_volume', float),
            'SPEECH_TO_TEXT_STATISTICS': ('statistics_enabled', self._parse_bool)
        }

        for env_var, config_mapping in env_mappings.items():
            env_value = os.getenv(env_var)
            if env_value is not None:
                if isinstance(config_mapping, tuple):
                    # 配置项需要类型转换
                    config_key, converter = config_mapping
                    try:
                        env_config[config_key] = converter(env_value)
                    except (ValueError, TypeError) as e:
                        print(f"[配置] 环境变量 {env_var} 转换失败: {e}")
                else:
                    # 直接映射
                    env_config[config_mapping] = env_value

        return env_config

    def _parse_bool(self, value: str) -> bool:
        """解析布尔值"""
        return value.lower() in ('true', '1', 'yes', 'on', 'enabled')

    def get(self, key: str, default: Any = None) -> Any:
        """获取配置值"""
        return self.config.get(key, default)

    def set(self, key: str, value: Any):
        """设置配置值（仅在内存中）"""
        self.config[key] = value

    def save(self):
        """保存配置到文件（仅保存非环境变量覆盖的配置）"""
        try:
            # 创建备份
            if self.config_file.exists():
                backup_file = self.config_file.with_suffix('.json.bak')
                import shutil
                shutil.copy2(self.config_file, backup_file)

            # 确保目录存在
            self.config_file.parent.mkdir(parents=True, exist_ok=True)

            # 保存配置
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, ensure_ascii=False, indent=2)

            print(f"[配置] 配置已保存到: {self.config_file}")
            return True
        except Exception as e:
            print(f"[配置] 保存配置失败: {e}")
            return False

    def create_template(self):
        """创建配置模板文件"""
        try:
            template_content = {
                "_comment": "这是一个配置模板文件，实际使用时请复制为config.json并填入真实配置",
                "_security_note": "不要将包含真实API密钥的config.json文件提交到版本控制系统",
                "_environment_variables": {
                    "SPEECH_TO_TEXT_API_KEY": "DashScope API密钥",
                    "SPEECH_TO_TEXT_HOTKEY": "录音触发键",
                    "SPEECH_TO_TEXT_LANGUAGE": "识别语言 (zh/en/ja/ko)",
                    "SPEECH_TO_TEXT_OUTPUT_METHOD": "输出方式 (paste/type)"
                },
                **self._get_default_config()
            }

            with open(self.template_file, 'w', encoding='utf-8') as f:
                json.dump(template_content, f, ensure_ascii=False, indent=2)

            print(f"[配置] 配置模板已创建: {self.template_file}")
            return True
        except Exception as e:
            print(f"[配置] 创建配置模板失败: {e}")
            return False

    def validate_config(self) -> bool:
        """验证配置有效性"""
        required_fields = ['api_key']

        for field in required_fields:
            if not self.get(field):
                print(f"[配置] 必需配置项缺失: {field}")
                return False

        # 验证API密钥格式（DashScope API密钥通常以sk-开头）
        api_key = self.get('api_key')
        if api_key and not api_key.startswith('sk-'):
            print(f"[配置] API密钥格式可能不正确")
            return False

        return True

    def get_masked_config(self) -> Dict[str, Any]:
        """获取隐藏敏感信息的配置（用于显示）"""
        masked_config = self.config.copy()

        # 隐藏API密钥
        if 'api_key' in masked_config and masked_config['api_key']:
            api_key = masked_config['api_key']
            masked_config['api_key'] = api_key[:8] + '...' if len(api_key) > 8 else '***'

        return masked_config

# 使用示例
if __name__ == '__main__':
    # 创建配置管理器
    config_manager = ConfigManager()

    # 创建配置模板
    config_manager.create_template()

    # 显示当前配置（隐藏敏感信息）
    print("当前配置:")
    print(json.dumps(config_manager.get_masked_config(), ensure_ascii=False, indent=2))

    # 验证配置
    if config_manager.validate_config():
        print("配置验证通过")
    else:
        print("配置验证失败")