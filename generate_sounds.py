from pydub import AudioSegment
import numpy as np
import os

# 确保输出目录存在
output_dir = "resources/sounds"
os.makedirs(output_dir, exist_ok=True)

# 生成简单的音效函数
def generate_sound(filename, duration_ms, frequency, volume=-10, fade_in=0, fade_out=0):
    """生成简单的正弦波音效"""
    # 采样率
    sample_rate = 44100
    
    # 生成正弦波数据
    t = np.linspace(0, duration_ms/1000, int(sample_rate * duration_ms/1000), endpoint=False)
    wave = np.sin(2 * np.pi * frequency * t)
    
    # 转换为音频片段
    audio = AudioSegment(
        wave.astype(np.float32).tobytes(),
        frame_rate=sample_rate,
        sample_width=4,
        channels=1
    )
    
    # 调整音量
    audio = audio + volume
    
    # 添加淡入淡出
    if fade_in > 0:
        audio = audio.fade_in(fade_in)
    if fade_out > 0:
        audio = audio.fade_out(fade_out)
    
    # 导出为WAV文件
    audio.export(os.path.join(output_dir, filename), format="wav")
    print(f"生成音效: {filename}")

# 生成火球发射音效（高频短音）
generate_sound("fireball.wav", 200, 800, -5, fade_in=10, fade_out=50)

# 生成护盾生成音效（中低频持续音）
generate_sound("shield.wav", 500, 200, -8, fade_in=50, fade_out=100)

# 生成旋风音效（旋转的高低频混合音）
def generate_tornado_sound(filename):
    sample_rate = 44100
    duration_ms = 1000
    t = np.linspace(0, duration_ms/1000, int(sample_rate * duration_ms/1000), endpoint=False)
    
    # 生成旋转音效：频率随时间变化
    frequency = 300 + 200 * np.sin(2 * np.pi * 2 * t)
    wave = np.sin(2 * np.pi * frequency * t)
    
    audio = AudioSegment(
        wave.astype(np.float32).tobytes(),
        frame_rate=sample_rate,
        sample_width=4,
        channels=1
    )
    
    audio = audio + (-10)
    audio = audio.fade_in(100).fade_out(200)
    audio.export(os.path.join(output_dir, filename), format="wav")
    print(f"生成音效: {filename}")

generate_tornado_sound("tornado.wav")

# 生成碰撞音效（短促的高频音）
generate_sound("collision.wav", 150, 1200, -3, fade_in=5, fade_out=30)

# 生成游戏结束音效（低沉的持续音）
generate_sound("game_over.wav", 800, 150, -12, fade_in=100, fade_out=200)

# 生成关卡提升音效（上升的音阶）
def generate_level_up_sound(filename):
    sample_rate = 44100
    duration_ms = 600
    
    # 生成上升音阶
    frequencies = [300, 400, 500, 600, 800, 1000]
    note_duration = duration_ms // len(frequencies)
    
    audio = AudioSegment.silent(duration=0)
    for freq in frequencies:
        t = np.linspace(0, note_duration/1000, int(sample_rate * note_duration/1000), endpoint=False)
        wave = np.sin(2 * np.pi * freq * t)
        note = AudioSegment(
            wave.astype(np.float32).tobytes(),
            frame_rate=sample_rate,
            sample_width=4,
            channels=1
        )
        note = note + (-8)
        audio += note
    
    audio = audio.fade_out(100)
    audio.export(os.path.join(output_dir, filename), format="wav")
    print(f"生成音效: {filename}")

generate_level_up_sound("level_up.wav")

# 生成简单的背景音乐（使用WAV格式，不需要ffmpeg）
def generate_background_music(filename):
    sample_rate = 44100
    duration_ms = 5000  # 5秒循环
    
    # 简单的和弦进行
    chords = [
        [200, 300, 400],   # C和弦
        [233, 333, 466],   # D#和弦
        [261, 392, 523],   # C和弦
        [330, 494, 659]    # G和弦
    ]
    
    chord_duration = duration_ms // len(chords)
    audio = AudioSegment.silent(duration=0)
    
    for chord in chords:
        t = np.linspace(0, chord_duration/1000, int(sample_rate * chord_duration/1000), endpoint=False)
        
        # 混合和弦音符
        chord_wave = np.zeros_like(t)
        for freq in chord:
            chord_wave += np.sin(2 * np.pi * freq * t)
        
        # 归一化
        chord_wave /= len(chord)
        
        chord_audio = AudioSegment(
            chord_wave.astype(np.float32).tobytes(),
            frame_rate=sample_rate,
            sample_width=4,
            channels=1
        )
        
        chord_audio = chord_audio + (-15)
        audio += chord_audio
    
    # 添加简单的鼓点
    def add_drum_beat(audio, interval_ms, beat_duration=50):
        drum_sound = AudioSegment.silent(duration=beat_duration)
        # 简单的鼓点（低频噪声）
        drum_data = np.random.normal(0, 0.5, int(sample_rate * beat_duration/1000))
        drum_segment = AudioSegment(
            drum_data.astype(np.float32).tobytes(),
            frame_rate=sample_rate,
            sample_width=4,
            channels=1
        )
        drum_segment = drum_segment + (-10)
        
        result = AudioSegment.silent(duration=0)
        for i in range(0, len(audio), interval_ms):
            result += audio[i:i+interval_ms] + drum_segment
        
        return result
    
    audio = add_drum_beat(audio, 1000)
    
    audio.export(os.path.join(output_dir, filename), format="wav")
    print(f"生成背景音乐: {filename}")

generate_background_music("background.wav")

print("所有音效生成完成！")
