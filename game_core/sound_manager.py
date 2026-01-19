import pygame
import os

class SoundManager:
    def __init__(self):
        # 初始化音频系统
        pygame.mixer.init()
        
        # 音效文件路径
        self.sounds_dir = "resources/sounds"
        
        # 加载音效
        self.sounds = {
            'fireball': self.load_sound('fireball.wav'),
            'shield': self.load_sound('shield.wav'),
            'tornado': self.load_sound('tornado.wav'),
            'collision': self.load_sound('collision.wav'),
            'game_over': self.load_sound('game_over.wav'),
            'level_up': self.load_sound('level_up.wav')
        }
        
        # 加载背景音乐
        self.background_music = self.load_music('background.wav')
        
        # 音量控制
        self.volume = 0.5
        pygame.mixer.music.set_volume(self.volume * 0.3)  # 背景音乐音量较低
        for sound in self.sounds.values():
            if sound:
                sound.set_volume(self.volume)
    
    def load_sound(self, filename):
        """加载音效文件"""
        try:
            sound_path = os.path.join(self.sounds_dir, filename)
            if os.path.exists(sound_path):
                return pygame.mixer.Sound(sound_path)
            else:
                print(f"音效文件不存在: {sound_path}")
                return None
        except Exception as e:
            print(f"加载音效失败: {e}")
            return None
    
    def load_music(self, filename):
        """加载背景音乐"""
        try:
            music_path = os.path.join(self.sounds_dir, filename)
            if os.path.exists(music_path):
                return music_path
            else:
                print(f"背景音乐文件不存在: {music_path}")
                return None
        except Exception as e:
            print(f"加载背景音乐失败: {e}")
            return None
    
    def play_sound(self, sound_name):
        """播放指定音效"""
        if sound_name in self.sounds and self.sounds[sound_name]:
            self.sounds[sound_name].play()
    
    def play_music(self, loop=True):
        """播放背景音乐"""
        if self.background_music:
            pygame.mixer.music.load(self.background_music)
            pygame.mixer.music.play(-1 if loop else 0)
    
    def stop_music(self):
        """停止背景音乐"""
        pygame.mixer.music.stop()
    
    def set_volume(self, volume):
        """设置音量"""
        self.volume = max(0.0, min(1.0, volume))
        pygame.mixer.music.set_volume(self.volume * 0.3)
        for sound in self.sounds.values():
            if sound:
                sound.set_volume(self.volume)
    
    def pause_music(self):
        """暂停背景音乐"""
        pygame.mixer.music.pause()
    
    def unpause_music(self):
        """继续播放背景音乐"""
        pygame.mixer.music.unpause()
