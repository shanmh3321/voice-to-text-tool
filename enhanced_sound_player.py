import winsound
import threading
import os
import sys
from pathlib import Path
import tempfile
import wave
import numpy as np
from typing import Optional

class EnhancedSoundPlayer:
    """增强版音效播放器，支持WAV文件和系统音效"""

    def __init__(self, config):
        self.config = config
        self.enabled = config.get('enable_sound_effects', True)

        # 默认音效配置
        self.start_freq = config.get('sound_start_freq', 800)
        self.start_duration = config.get('sound_start_duration', 150)
        self.stop_freq = config.get('sound_stop_freq', 400)
        self.stop_duration = config.get('sound_stop_duration', 200)

        # 音频文件路径
        self.sounds_dir = Path(__file__).parent / "sounds"
        self.sounds_dir.mkdir(exist_ok=True)

        # 音效文件配置
        self.start_sound_file = config.get('start_sound_file', '')
        self.stop_sound_file = config.get('stop_sound_file', '')

        # 如果没有指定音效文件，使用默认的beep音效
        self.use_beep_sounds = not (self.start_sound_file and self.stop_sound_file)

        # 创建默认音效文件
        if self.use_beep_sounds:
            self._create_default_sounds()

        print(f"[音效] 增强版音效播放器初始化完成")
        print(f"[音效] 使用{'系统beep' if self.use_beep_sounds else 'WAV文件'}音效")

    def _create_default_sounds(self):
        """创建默认的WAV音效文件"""
        try:
            # 创建开始录音音效（上升音调）
            start_file = self.sounds_dir / "start_recording.wav"
            if not start_file.exists():
                self._create_beep_wave(
                    filename=str(start_file),
                    frequency=self.start_freq,
                    duration=self.start_duration / 1000.0,
                    waveform='sine'
                )
                print(f"[音效] 创建开始录音音效: {start_file}")

            # 创建停止录音音效（下降音调）
            stop_file = self.sounds_dir / "stop_recording.wav"
            if not stop_file.exists():
                self._create_beep_wave(
                    filename=str(stop_file),
                    frequency=self.stop_freq,
                    duration=self.stop_duration / 1000.0,
                    waveform='sine'
                )
                print(f"[音效] 创建停止录音音效: {stop_file}")

            # 更新音效文件路径
            self.start_sound_file = str(start_file)
            self.stop_sound_file = str(stop_file)
            self.use_beep_sounds = False

        except Exception as e:
            print(f"[音效] 创建默认音效失败: {e}")
            print("[音效] 将使用系统beep音效")
            self.use_beep_sounds = True

    def _create_beep_wave(self, filename: str, frequency: int, duration: float,
                         sample_rate: int = 44100, amplitude: float = 0.5,
                         waveform: str = 'sine'):
        """创建WAV音效文件"""
        try:
            # 生成音频数据
            t = np.linspace(0, duration, int(sample_rate * duration), False)

            if waveform == 'sine':
                audio_data = amplitude * np.sin(2 * np.pi * frequency * t)
            elif waveform == 'square':
                audio_data = amplitude * np.sign(np.sin(2 * np.pi * frequency * t))
            elif waveform == 'triangle':
                audio_data = amplitude * (2 * np.abs(2 * (t * frequency - np.floor(t * frequency + 0.5))) - 1)
            else:
                audio_data = amplitude * np.sin(2 * np.pi * frequency * t)

            # 转换为16位整数
            audio_data = (audio_data * 32767).astype(np.int16)

            # 保存为WAV文件
            with wave.open(filename, 'wb') as wav_file:
                wav_file.setnchannels(1)  # 单声道
                wav_file.setsampwidth(2)  # 16位
                wav_file.setframerate(sample_rate)
                wav_file.writeframes(audio_data.tobytes())

        except Exception as e:
            raise Exception(f"创建WAV文件失败: {e}")

    def _play_wav_file(self, filename: str):
        """播放WAV文件"""
        try:
            if os.path.exists(filename):
                winsound.PlaySound(filename, winsound.SND_FILENAME | winsound.SND_ASYNC)
                print(f"[音效] 播放WAV文件: {filename}")
            else:
                print(f"[音效] WAV文件不存在: {filename}")
                raise FileNotFoundError(f"音效文件不存在: {filename}")
        except Exception as e:
            print(f"[音效] 播放WAV文件失败: {e}")
            raise

    def _play_beep_sound(self, frequency: int, duration: int):
        """播放系统beep音效"""
        try:
            winsound.Beep(frequency, duration)
            print(f"[音效] 播放系统beep: {frequency}Hz, {duration}ms")
        except Exception as e:
            print(f"[音效] 播放系统beep失败: {e}")

    def play_start_sound(self):
        """播放开始录音音效"""
        if not self.enabled:
            return

        try:
            if self.use_beep_sounds:
                self._play_beep_sound(self.start_freq, self.start_duration)
            else:
                self._play_wav_file(self.start_sound_file)
        except Exception as e:
            print(f"[音效] 播放开始音效失败: {e}")
            # 回退到系统beep
            self._play_beep_sound(self.start_freq, self.start_duration)

    def play_stop_sound(self):
        """播放停止录音音效"""
        if not self.enabled:
            return

        try:
            if self.use_beep_sounds:
                self._play_beep_sound(self.stop_freq, self.stop_duration)
            else:
                self._play_wav_file(self.stop_sound_file)
        except Exception as e:
            print(f"[音效] 播放停止音效失败: {e}")
            # 回退到系统beep
            self._play_beep_sound(self.stop_freq, self.stop_duration)

    def play_start_sound_async(self):
        """异步播放开始录音音效"""
        if self.enabled:
            threading.Thread(target=self.play_start_sound, daemon=True).start()

    def play_stop_sound_async(self):
        """异步播放停止录音音效"""
        if self.enabled:
            threading.Thread(target=self.play_stop_sound, daemon=True).start()

    def play_custom_sound(self, sound_file: str, async_play: bool = True):
        """播放自定义音效文件"""
        if not self.enabled:
            return

        def play():
            try:
                if os.path.exists(sound_file):
                    winsound.PlaySound(sound_file, winsound.SND_FILENAME | winsound.SND_ASYNC)
                    print(f"[音效] 播放自定义音效: {sound_file}")
                else:
                    print(f"[音效] 自定义音效文件不存在: {sound_file}")
            except Exception as e:
                print(f"[音效] 播放自定义音效失败: {e}")

        if async_play:
            threading.Thread(target=play, daemon=True).start()
        else:
            play()

    def test_sounds(self):
        """测试所有音效"""
        if not self.enabled:
            print("[音效] 音效功能已禁用")
            return

        print("[音效] 开始测试音效...")

        # 测试开始音效
        print("[音效] 测试开始录音音效...")
        self.play_start_sound()
        time.sleep(0.5)

        # 测试停止音效
        print("[音效] 测试停止录音音效...")
        self.play_stop_sound()
        time.sleep(0.5)

        print("[音效] 音效测试完成")

    def set_enabled(self, enabled: bool):
        """设置音效启用状态"""
        self.enabled = enabled
        print(f"[音效] 音效功能已{'启用' if enabled else '禁用'}")

    def get_sound_info(self) -> dict:
        """获取音效信息"""
        return {
            'enabled': self.enabled,
            'use_beep_sounds': self.use_beep_sounds,
            'start_sound_file': self.start_sound_file,
            'stop_sound_file': self.stop_sound_file,
            'start_freq': self.start_freq,
            'start_duration': self.start_duration,
            'stop_freq': self.stop_freq,
            'stop_duration': self.stop_duration
        }

# 音效管理器全局实例
enhanced_sound_player = None

def create_enhanced_sound_player(config):
    """创建增强版音效播放器"""
    global enhanced_sound_player
    if enhanced_sound_player is None:
        enhanced_sound_player = EnhancedSoundPlayer(config)
    return enhanced_sound_player

def get_enhanced_sound_player() -> Optional[EnhancedSoundPlayer]:
    """获取音效播放器实例"""
    return enhanced_sound_player

# 为了向后兼容，保持原有接口
class SoundPlayer(EnhancedSoundPlayer):
    """兼容旧版本的SoundPlayer类"""
    pass