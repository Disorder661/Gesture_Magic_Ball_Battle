import pygame
import random
import sys
import os
import math

# 将当前目录添加到Python路径中
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 导入仅用于键盘控制的游戏核心功能
from game_core.sound_manager import SoundManager

# 初始设置摄像头可用
CAMERA_AVAILABLE = True

# 导入摄像头和手势识别所需的库
import cv2
import numpy as np
from gesture_recognition.hand_gesture_recognizer import HandGestureRecognizer, GestureType

class GameEngine:
    def __init__(self):
        # 初始化Pygame
        pygame.init()
        
        # 设置游戏窗口
        self.screen_width = 800
        self.screen_height = 600
        self.screen = pygame.display.set_mode((self.screen_width, self.screen_height))
        pygame.display.set_caption("手势魔法球大作战")
        
        # 初始化时钟
        self.clock = pygame.time.Clock()
        self.fps = 60
        
        # 尝试初始化真实摄像头
        self.camera_available = False
        self.camera = None
        self.current_frame = None
        self.simulated_frame = pygame.Surface((self.screen_width, self.screen_height))
        self.frame_counter = 0
        
        try:
            # 尝试打开摄像头
            self.camera = cv2.VideoCapture(0)
            if self.camera.isOpened():
                self.camera_available = True
                print("使用真实摄像头模式运行")
            else:
                self.camera = None
                print("真实摄像头不可用，使用模拟摄像头模式运行")
        except Exception as e:
            print(f"初始化摄像头失败: {e}")
            self.camera = None
        
        # 初始化手势识别器
        self.gesture_recognizer = HandGestureRecognizer()
        print("手势识别功能已启用")
        
        # 游戏状态
        self.game_state = "start"  # start, playing, game_over
        self.score = 0
        self.level = 1
        self.lives = 3
        
        # 游戏元素
        self.meteors = []
        self.fireballs = []
        self.shields = []
        self.tornadoes = []
        
        # 魔法效果状态
        self.shield_active = False
        self.shield_duration = 0
        
        # 技能冷却时间（单位：帧，60fps）
        self.fireball_cooldown = 0
        self.fireball_cooldown_duration = 30  # 0.5秒 = 30帧
        
        # 几何图形管理
        self.geometric_shapes = []  # 存储动态几何图形的列表
        self.shape_spawn_timer = 0  # 图形生成定时器（帧）
        self.shape_spawn_interval = 30  # 每0.5秒生成一个图形（60fps * 0.5s）
        self.shape_lifetime = 120  # 图形生命周期（帧，2秒 = 60fps * 2s）
        self.background_surface = None  # 基础背景表面
        
        # 颜色定义
        self.BLACK = (0, 0, 0)
        self.WHITE = (255, 255, 255)
        self.RED = (255, 0, 0)
        self.GREEN = (0, 255, 0)
        self.BLUE = (0, 0, 255)
        self.YELLOW = (255, 255, 0)
        
        # 加载字体 - 使用支持中文的字体
        self.font = pygame.font.SysFont(['SimHei', 'Microsoft YaHei', 'Arial'], 36)
        
        # 初始化音效管理器
        self.sound_manager = SoundManager()
        
        # 游戏参数
        self.meteor_spawn_rate = 0.5  # 每秒生成陨石数量（减缓）
        self.meteor_speed = 3  # 减缓陨石移动速度
        self.fireball_speed = 10
        
        # 初始化开始界面，生成5-10个几何图形
        self.reset_to_start()
        
    def run(self):
        """游戏主循环"""
        while True:
            self.handle_events()
            
            if self.game_state == "start":
                self.show_start_screen()
            elif self.game_state == "playing":
                self.game_update()
                self.game_render()
            elif self.game_state == "game_over":
                self.show_game_over_screen()
            
            pygame.display.flip()
            self.clock.tick(self.fps)
    
    def handle_events(self):
        """处理游戏事件"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.quit()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.quit()
                elif event.key == pygame.K_SPACE:
                    if self.game_state == "start":
                        self.start_game()
                    elif self.game_state == "game_over":
                        self.reset_to_start()  # 回到开始界面，生成新的几何图形
                # 添加按键控制技能释放（作为摄像头手势识别的备份）
                elif self.game_state == "playing":
                    if event.key == pygame.K_f:
                        # F键：发射火球（对应握拳手势）
                        self.shoot_fireball()
                    elif event.key == pygame.K_s:
                        # S键：生成护盾（对应张开手手势）
                        self.activate_shield()
                    elif event.key == pygame.K_t:
                        # T键：触发旋风（对应食指画圈手势）
                        self.activate_tornado()
    
    def start_game(self):
        """开始游戏"""
        self.game_state = "playing"
        self.reset_game_elements()
        self.geometric_shapes.clear()  # 清除几何图形
        # 播放背景音乐
        self.sound_manager.play_music()
    
    def reset_game(self):
        """重置游戏"""
        self.score = 0
        self.level = 1
        self.lives = 3
        self.reset_game_elements()
        self.game_state = "playing"
    
    def reset_to_start(self):
        """重置到开始界面状态"""
        self.game_state = "start"
        self.geometric_shapes.clear()  # 清除现有几何图形
        # 一次性生成5-10个几何图形
        shape_count = random.randint(5, 10)
        for _ in range(shape_count):
            self.create_geometric_shape()
    
    def reset_game_elements(self):
        """重置游戏元素"""
        self.meteors.clear()
        self.fireballs.clear()
        self.shields.clear()
        self.tornadoes.clear()
        self.geometric_shapes.clear()  # 重置几何图形列表
        self.shield_active = False
        self.shield_duration = 0
    
    def game_update(self):
        """更新游戏状态"""
        # 只有在摄像头不可用时才更新模拟画面
        if not self.camera_available or self.camera is None:
            self.update_simulated_camera()
        
        # 生成陨石
        self.spawn_meteors()
        
        # 更新陨石位置
        for meteor in self.meteors:
            meteor.update()
        
        # 更新火球位置
        for fireball in self.fireballs:
            fireball.update()
        
        # 更新护盾状态
        if self.shield_active:
            self.shield_duration -= 1
            if self.shield_duration <= 0:
                self.shield_active = False
        
        # 更新龙卷风效果
        for tornado in self.tornadoes:
            tornado.update()
        
        # 更新技能冷却时间
        if self.fireball_cooldown > 0:
            self.fireball_cooldown -= 1
        
        # 碰撞检测
        self.check_collisions()
        
        # 清理超出屏幕的元素
        self.cleanup_elements()
        
        # 手势识别处理
        self.handle_gestures()
        
        # 检查关卡进度
        self.check_level_progress()
        
        # 检查游戏结束条件
        if self.lives <= 0:
            self.game_state = "game_over"
            # 播放游戏结束音效
            self.sound_manager.play_sound('game_over')
            self.sound_manager.stop_music()
    
    def update_simulated_camera(self):
        """更新模拟摄像头画面"""
        # 生成动态彩色背景作为模拟摄像头画面
        self.frame_counter += 1
        
        # 使用正弦函数生成动态变化的颜色
        r = int((math.sin(self.frame_counter * 0.01) + 1) * 127)
        g = int((math.sin(self.frame_counter * 0.02 + 2) + 1) * 127)
        b = int((math.sin(self.frame_counter * 0.03 + 4) + 1) * 127)
        
        # 填充背景色
        self.simulated_frame.fill((r, g, b))
        
        # 绘制一些动态元素模拟摄像头画面
        for i in range(10):
            x = int(math.sin(self.frame_counter * 0.05 + i) * 300 + self.screen_width // 2)
            y = int(math.sin(self.frame_counter * 0.07 + i) * 200 + self.screen_height // 2)
            size = random.randint(5, 20)
            pygame.draw.circle(self.simulated_frame, (255 - r, 255 - g, 255 - b), (x, y), size)
    
    def game_render(self):
        """渲染游戏画面"""
        # 绘制不规则几何渐变背景
        if self.game_state == "start" or self.game_state == "game_over":
            self.draw_geometric_gradient_background()
        else:
            # 使用模拟摄像头画面作为游戏背景
            self.screen.blit(self.simulated_frame, (0, 0))
        
        # 绘制游戏元素
        for meteor in self.meteors:
            meteor.draw(self.screen)
        
        for fireball in self.fireballs:
            fireball.draw(self.screen)
        
        if self.shield_active:
            # 绘制动态护盾效果
            shield_center = (self.screen_width // 2, self.screen_height // 2)
            shield_radius = 100
            
            # 添加旋转效果
            current_time = pygame.time.get_ticks()
            rotation_angle = current_time * 0.1
            
            # 绘制多层护盾环
            for i in range(3):
                ring_radius = shield_radius + i * 5
                alpha = int(150 * (1 - i * 0.3))
                ring_color = (self.BLUE[0], self.BLUE[1], self.BLUE[2], alpha)
                pygame.draw.circle(self.screen, ring_color, shield_center, ring_radius, 3)
            
            # 绘制旋转的能量线条
            for i in range(8):
                angle = rotation_angle + i * 45
                end_x = shield_center[0] + shield_radius * 0.8 * math.cos(math.radians(angle))
                end_y = shield_center[1] + shield_radius * 0.8 * math.sin(math.radians(angle))
                pygame.draw.line(self.screen, self.BLUE, shield_center, (int(end_x), int(end_y)), 2)
            
            # 添加发光效果
            glow_surface = pygame.Surface((shield_radius * 3, shield_radius * 3), pygame.SRCALPHA)
            pygame.draw.circle(glow_surface, (self.BLUE[0], self.BLUE[1], self.BLUE[2], 30), 
                              (shield_radius * 1.5, shield_radius * 1.5), shield_radius * 1.5)
            self.screen.blit(glow_surface, (shield_center[0] - shield_radius * 1.5, 
                                          shield_center[1] - shield_radius * 1.5))
        
        for tornado in self.tornadoes:
            tornado.draw(self.screen)
        
        # 显示得分和生命值
        self.draw_ui()
    
    def create_geometric_shape(self):
        """创建一个新的几何图形"""
        # 随机形状类型
        shape_type = random.choice(['rect', 'circle', 'polygon', 'ellipse'])
        
        # 随机位置和大小
        x = random.randint(0, self.screen_width)
        y = random.randint(0, self.screen_height)
        width = random.randint(50, 300)
        height = random.randint(50, 300)
        
        # 随机颜色
        r = random.randint(0, 255)
        g = random.randint(0, 255)
        b = random.randint(0, 255)
        
        # 随机旋转角度（仅用于矩形）
        angle = random.randint(0, 360) if shape_type == 'rect' else 0
        
        # 创建多边形的顶点（如果是多边形）
        points = []
        if shape_type == 'polygon':
            sides = random.randint(3, 8)
            for i in range(sides):
                point_angle = (360 / sides) * i
                px = x + int(math.cos(math.radians(point_angle)) * width // 2)
                py = y + int(math.sin(math.radians(point_angle)) * height // 2)
                points.append((px, py))
        
        # 存储图形信息，包括生命周期
        shape = {
            'type': shape_type,
            'x': x,
            'y': y,
            'width': width,
            'height': height,
            'color': (r, g, b),
            'angle': angle,
            'points': points,
            'life': self.shape_lifetime,
            'max_life': self.shape_lifetime
        }
        
        self.geometric_shapes.append(shape)
    
    def update_geometric_shapes(self):
        """更新所有几何图形的状态，包括生命周期和透明度"""
        # 只有在非开始界面时才自动生成新图形
        if self.game_state != "start":
            # 检查是否需要生成新图形
            self.shape_spawn_timer += 1
            if self.shape_spawn_timer >= self.shape_spawn_interval:
                self.create_geometric_shape()
                self.shape_spawn_timer = 0
        
        # 更新现有图形
        for shape in self.geometric_shapes[:]:
            # 减少生命周期
            shape['life'] -= 1
            
            # 如果生命周期结束，移除图形
            if shape['life'] <= 0:
                self.geometric_shapes.remove(shape)
            
            # 在开始界面，当图形数量不足时，补充新图形
            if self.game_state == "start" and len(self.geometric_shapes) < 5:
                self.create_geometric_shape()
    
    def draw_geometric_shape(self, screen, shape):
        """绘制单个几何图形，带有渐变透明度效果"""
        # 计算当前透明度（2秒内从100%渐变到0%）
        alpha = int(255 * (shape['life'] / shape['max_life']))
        current_color = (*shape['color'], alpha)
        
        # 根据形状类型绘制
        if shape['type'] == 'rect':
            # 创建矩形表面
            rect_surface = pygame.Surface((shape['width'], shape['height']), pygame.SRCALPHA)
            pygame.draw.rect(rect_surface, current_color, (0, 0, shape['width'], shape['height']), border_radius=random.randint(0, 50))
            # 旋转并绘制到屏幕上
            rotated_rect = pygame.transform.rotate(rect_surface, shape['angle'])
            screen.blit(rotated_rect, (shape['x'] - rotated_rect.get_width() // 2, shape['y'] - rotated_rect.get_height() // 2))
        
        elif shape['type'] == 'circle':
            radius = min(shape['width'], shape['height']) // 2
            pygame.draw.circle(screen, current_color, (shape['x'], shape['y']), radius)
        
        elif shape['type'] == 'polygon':
            pygame.draw.polygon(screen, current_color, shape['points'])
        
        elif shape['type'] == 'ellipse':
            pygame.draw.ellipse(screen, current_color, (shape['x'] - shape['width'] // 2, shape['y'] - shape['height'] // 2, shape['width'], shape['height']))
    
    def draw_geometric_gradient_background(self):
        """绘制不规则几何渐变背景"""
        # 初始化背景（只做一次）
        if self.background_surface is None:
            self.background_surface = pygame.Surface((self.screen_width, self.screen_height), pygame.SRCALPHA)
            # 绘制基础背景色
            self.background_surface.fill((0, 0, 0, 0))
            
            # 添加中心发光效果（静态）
            center_x, center_y = self.screen_width // 2, self.screen_height // 2
            for i in range(3):
                glow_radius = (i + 1) * 150
                glow_surface = pygame.Surface((glow_radius * 2, glow_radius * 2), pygame.SRCALPHA)
                glow_color = (255, 255, 255, 20 - i * 5)
                pygame.draw.circle(glow_surface, glow_color, (glow_radius, glow_radius), glow_radius)
                self.background_surface.blit(glow_surface, (center_x - glow_radius, center_y - glow_radius))
        
        # 绘制基础背景
        self.screen.blit(self.background_surface, (0, 0))
        
        # 更新几何图形
        self.update_geometric_shapes()
        
        # 绘制所有几何图形
        for shape in self.geometric_shapes:
            self.draw_geometric_shape(self.screen, shape)
    
    def show_start_screen(self):
        """显示开始界面"""
        # 绘制不规则几何渐变背景
        self.draw_geometric_gradient_background()
        
        # 游戏标题
        title_font = pygame.font.SysFont(['SimHei', 'Microsoft YaHei', 'Arial'], 72)
        title = title_font.render("手势魔法球大作战", True, self.YELLOW)
        title_rect = title.get_rect(center=(self.screen_width//2, self.screen_height//2 - 100))
        self.screen.blit(title, title_rect)
        
        # 副标题
        subtitle_font = pygame.font.SysFont(['SimHei', 'Microsoft YaHei', 'Arial'], 36)
        subtitle = subtitle_font.render("用手势控制魔法，保卫宇宙！", True, self.WHITE)
        subtitle_rect = subtitle.get_rect(center=(self.screen_width//2, self.screen_height//2 - 40))
        self.screen.blit(subtitle, subtitle_rect)
        
        # 开始游戏提示
        start_text = self.font.render("按空格键开始游戏", True, self.GREEN)
        start_rect = start_text.get_rect(center=(self.screen_width//2, self.screen_height//2 + 50))
        self.screen.blit(start_text, start_rect)
        
        # 手势说明
        gesture_font = pygame.font.SysFont(['SimHei', 'Microsoft YaHei', 'Arial'], 24)
        fist_text = gesture_font.render("握拳：发射火球", True, self.RED)
        open_hand_text = gesture_font.render("张开手：生成护盾", True, self.BLUE)
        circle_text = gesture_font.render("画圈：触发旋风", True, self.WHITE)
        
        self.screen.blit(fist_text, (50, self.screen_height - 120))
        self.screen.blit(open_hand_text, (50, self.screen_height - 90))
        self.screen.blit(circle_text, (50, self.screen_height - 60))
        
        # 退出提示
        exit_text = gesture_font.render("按ESC键退出游戏", True, self.WHITE)
        exit_rect = exit_text.get_rect(center=(self.screen_width//2, self.screen_height - 30))
        self.screen.blit(exit_text, exit_rect)
    
    def show_game_over_screen(self):
        """显示游戏结束界面"""
        # 绘制不规则几何渐变背景
        self.draw_geometric_gradient_background()
        
        # 游戏结束标题
        game_over_font = pygame.font.SysFont(['SimHei', 'Microsoft YaHei', 'Arial'], 72)
        game_over = game_over_font.render("游戏结束", True, self.RED)
        game_over_rect = game_over.get_rect(center=(self.screen_width//2, self.screen_height//2 - 150))
        self.screen.blit(game_over, game_over_rect)
        
        # 游戏统计信息
        stats_font = pygame.font.SysFont(['SimHei', 'Microsoft YaHei', 'Arial'], 36)
        score_text = stats_font.render(f"最终得分: {self.score}", True, self.YELLOW)
        level_text = stats_font.render(f"达到关卡: {self.level}", True, self.WHITE)
        
        score_rect = score_text.get_rect(center=(self.screen_width//2, self.screen_height//2 - 60))
        level_rect = level_text.get_rect(center=(self.screen_width//2, self.screen_height//2 - 20))
        
        self.screen.blit(score_text, score_rect)
        self.screen.blit(level_text, level_rect)
        
        # 重新开始提示
        restart_text = self.font.render("按空格键重新开始", True, self.GREEN)
        restart_rect = restart_text.get_rect(center=(self.screen_width//2, self.screen_height//2 + 50))
        self.screen.blit(restart_text, restart_rect)
        
        # 退出提示
        exit_text = self.font.render("按ESC键退出游戏", True, self.WHITE)
        exit_rect = exit_text.get_rect(center=(self.screen_width//2, self.screen_height//2 + 90))
        self.screen.blit(exit_text, exit_rect)
    
    def draw_ui(self):
        """绘制游戏UI"""
        # 绘制UI背景板
        ui_bg = pygame.Surface((200, 150), pygame.SRCALPHA)
        pygame.draw.rect(ui_bg, (0, 0, 0, 128), (0, 0, 200, 150), border_radius=10)
        self.screen.blit(ui_bg, (10, 10))
        
        # 显示得分
        score_font = pygame.font.SysFont(['SimHei', 'Microsoft YaHei', 'Arial'], 32)
        score_label = score_font.render("得分", True, self.YELLOW)
        score_value = score_font.render(f"{self.score}", True, self.WHITE)
        self.screen.blit(score_label, (20, 20))
        self.screen.blit(score_value, (20, 50))
        
        # 显示生命值
        lives_label = score_font.render("生命", True, self.RED)
        lives_value = score_font.render(f"{self.lives}", True, self.WHITE)
        self.screen.blit(lives_label, (20, 80))
        self.screen.blit(lives_value, (20, 110))
        
        # 显示关卡
        level_bg = pygame.Surface((150, 50), pygame.SRCALPHA)
        pygame.draw.rect(level_bg, (0, 0, 0, 128), (0, 0, 150, 50), border_radius=10)
        self.screen.blit(level_bg, (self.screen_width - 160, 10))
        
        level_font = pygame.font.SysFont(['SimHei', 'Microsoft YaHei', 'Arial'], 28)
        level_text = level_font.render(f"关卡 {self.level}", True, self.GREEN)
        level_rect = level_text.get_rect(center=(self.screen_width - 85, 35))
        self.screen.blit(level_text, level_rect)
        
        # 显示护盾状态
        if self.shield_active:
            shield_bar_width = 100
            shield_bar_height = 10
            shield_percent = self.shield_duration / 120
            shield_bg_rect = pygame.Rect(self.screen_width - 160, 70, shield_bar_width, shield_bar_height)
            shield_fill_rect = pygame.Rect(self.screen_width - 160, 70, shield_bar_width * shield_percent, shield_bar_height)
            
            pygame.draw.rect(self.screen, (0, 0, 0, 128), shield_bg_rect, border_radius=5)
            pygame.draw.rect(self.screen, self.BLUE, shield_fill_rect, border_radius=5)
            
            shield_text = level_font.render("护盾", True, self.BLUE)
            self.screen.blit(shield_text, (self.screen_width - 160, 90))
    
    def handle_gestures(self):
        """处理手势识别"""
        if self.camera_available and self.camera is not None:
            try:
                # 从摄像头获取帧
                ret, frame = self.camera.read()
                if ret:
                    self.current_frame = frame
                    
                    # 调用手势识别器
                    gesture, processed_frame, hand_pos = self.gesture_recognizer.recognize_gesture(frame)
                    
                    # 根据识别到的手势执行相应动作
                    self.execute_gesture_action(gesture)
                    
                    # 将OpenCV帧转换为Pygame格式，用于显示
                    self.display_camera_feed(processed_frame)
                else:
                    # 摄像头无法获取帧，显示模拟画面
                    self.display_simulated_camera()
            except Exception as e:
                # 出现错误时，显示模拟画面
                print(f"手势识别出错: {e}")
                self.display_simulated_camera()
        else:
            # 摄像头不可用，显示模拟画面
            self.display_simulated_camera()
    
    def execute_gesture_action(self, gesture):
        """根据手势执行相应动作"""
        if gesture == GestureType.FIST:
            # 握拳：发射火球
            self.shoot_fireball()
        elif gesture == GestureType.OPEN_HAND:
            # 五指张开：生成护盾
            self.activate_shield()
        elif gesture == GestureType.INDEX_CIRCLE:
            # 食指画圈：触发旋风
            self.activate_tornado()
    
    def display_camera_feed(self, frame):
        """将OpenCV帧转换为Pygame格式并显示"""
        # 转换颜色空间（BGR -> RGB）
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # 调整大小以适应屏幕
        resized_frame = cv2.resize(rgb_frame, (self.screen_width, self.screen_height))
        
        # 转换为Pygame表面
        pygame_surface = pygame.surfarray.make_surface(resized_frame.swapaxes(0, 1))
        
        # 保存当前帧，用于游戏渲染
        self.simulated_frame = pygame_surface
    
    def display_simulated_camera(self):
        """显示模拟摄像头画面"""
        # 更新模拟摄像头画面
        self.update_simulated_camera()
    
    def shoot_fireball(self):
        """发射火球：从中心向周围发射一圈火焰弹"""
        # 检查火焰弹冷却时间
        if self.fireball_cooldown > 0:
            return
        
        center_x = self.screen_width // 2
        center_y = self.screen_height // 2
        
        # 发射火焰弹的数量（360度均匀分布）
        fireball_count = 16  # 16个火球，每22.5度一个
        
        for i in range(fireball_count):
            # 计算每个火球的角度
            angle = (360 / fireball_count) * i
            
            fireball = Fireball(
                center_x, 
                center_y, 
                self.fireball_speed, 
                angle
            )
            self.fireballs.append(fireball)
        
        # 设置火焰弹冷却时间（0.5秒）
        self.fireball_cooldown = self.fireball_cooldown_duration
        
        # 播放火球音效
        self.sound_manager.play_sound('fireball')
    
    def activate_shield(self):
        """激活护盾"""
        self.shield_active = True
        self.shield_duration = 120  # 持续2秒（60fps）
        # 播放护盾音效
        self.sound_manager.play_sound('shield')
    
    def activate_tornado(self):
        """激活旋风"""
        tornado = Tornado(self.screen_width // 2, self.screen_height // 2)
        self.tornadoes.append(tornado)
        # 播放旋风音效
        self.sound_manager.play_sound('tornado')
    
    def spawn_meteors(self):
        """生成陨石"""
        if random.random() < self.meteor_spawn_rate / self.fps:
            x = random.randint(0, self.screen_width)
            meteor = Meteor(x, 0, self.meteor_speed)
            self.meteors.append(meteor)
    
    def check_collisions(self):
        """优化的碰撞检测"""
        # 火球与陨石碰撞
        for fireball in self.fireballs[:]:
            fb_x, fb_y, fb_r = fireball.x, fireball.y, fireball.radius
            for meteor in self.meteors[:]:
                m_x, m_y, m_r = meteor.x, meteor.y, meteor.radius
                
                # 计算距离的平方，避免开方运算
                dx = fb_x - m_x
                dy = fb_y - m_y
                distance_sq = dx * dx + dy * dy
                
                if distance_sq < (fb_r + m_r) ** 2:
                    self.fireballs.remove(fireball)
                    self.meteors.remove(meteor)
                    self.score += 10
                    # 播放碰撞音效
                    self.sound_manager.play_sound('collision')
                    break  # 火球已消失，跳出循环
        
        # 陨石与护盾碰撞
        if self.shield_active:
            shield_x, shield_y = self.screen_width // 2, self.screen_height // 2
            shield_r = 100
            
            for meteor in self.meteors[:]:
                m_x, m_y, m_r = meteor.x, meteor.y, meteor.radius
                dx = shield_x - m_x
                dy = shield_y - m_y
                distance_sq = dx * dx + dy * dy
                
                if distance_sq < (shield_r + m_r) ** 2:
                    self.meteors.remove(meteor)
                    self.score += 5
                    # 播放碰撞音效
                    self.sound_manager.play_sound('collision')
        
        # 陨石与玩家碰撞
        else:
            player_x, player_y = self.screen_width // 2, self.screen_height - 50
            player_r = 25
            
            for meteor in self.meteors[:]:
                m_x, m_y, m_r = meteor.x, meteor.y, meteor.radius
                dx = player_x - m_x
                dy = player_y - m_y
                distance_sq = dx * dx + dy * dy
                
                if distance_sq < (player_r + m_r) ** 2:
                    self.meteors.remove(meteor)
                    self.lives -= 1
                    # 播放碰撞音效
                    self.sound_manager.play_sound('collision')
        
        # 旋风与陨石碰撞
        for tornado in self.tornadoes:
            t_x, t_y, t_r = tornado.x, tornado.y, tornado.radius
            for meteor in self.meteors[:]:
                m_x, m_y, m_r = meteor.x, meteor.y, meteor.radius
                dx = t_x - m_x
                dy = t_y - m_y
                distance_sq = dx * dx + dy * dy
                
                if distance_sq < (t_r + m_r) ** 2:
                    self.meteors.remove(meteor)
                    self.score += 15
                    # 播放碰撞音效
                    self.sound_manager.play_sound('collision')
    
    def cleanup_elements(self):
        """清理超出屏幕的元素"""
        # 清理陨石
        for meteor in self.meteors[:]:
            if meteor.y > self.screen_height:
                self.meteors.remove(meteor)
        
        # 清理火球
        for fireball in self.fireballs[:]:
            if fireball.y < 0:
                self.fireballs.remove(fireball)
        
        # 清理龙卷风
        for tornado in self.tornadoes[:]:
            if tornado.lifetime <= 0:
                self.tornadoes.remove(tornado)
    
    def check_level_progress(self):
        """检查关卡进度，实现关卡递进"""
        # 每100分升级一次
        required_score = self.level * 100
        if self.score >= required_score:
            self.level += 1
            self.increase_difficulty()
            # 播放关卡提升音效
            self.sound_manager.play_sound('level_up')
    
    def increase_difficulty(self):
        """随着关卡提升增加游戏难度"""
        # 增加陨石生成率（减缓增长速度）
        self.meteor_spawn_rate += 0.25
        # 增加陨石速度（减缓增长速度）
        self.meteor_speed += 0.5
        # 限制最大难度（降低上限）
        self.meteor_spawn_rate = min(self.meteor_spawn_rate, 3.0)
        self.meteor_speed = min(self.meteor_speed, 10)
    
    def quit(self):
        """退出游戏"""
        # 释放摄像头资源
        if self.camera is not None:
            self.camera.release()
        pygame.quit()
        sys.exit()


class Meteor(pygame.sprite.Sprite):
    """陨石类"""
    def __init__(self, x, y, speed):
        super().__init__()
        self.x = x
        self.y = y
        self.speed = speed
        self.radius = random.randint(10, 30)
        self.color = (random.randint(100, 200), random.randint(100, 200), random.randint(100, 200))
    
    def update(self):
        """更新陨石位置"""
        self.y += self.speed
    
    def draw(self, screen):
        """绘制陨石"""
        pygame.draw.circle(screen, self.color, (self.x, self.y), self.radius)


class Fireball(pygame.sprite.Sprite):
    """火球类"""
    def __init__(self, x, y, speed, angle=0):
        super().__init__()
        self.x = x
        self.y = y
        self.speed = speed
        self.radius = 8
        self.color = (255, 165, 0)
        self.trail = []  # 火球拖尾效果
        self.max_trail_length = 5
        
        # 计算速度分量，根据角度向不同方向发射
        self.dx = math.cos(math.radians(angle)) * self.speed
        self.dy = math.sin(math.radians(angle)) * self.speed
    
    def update(self):
        """更新火球位置"""
        # 添加拖尾点
        self.trail.append((self.x, self.y))
        if len(self.trail) > self.max_trail_length:
            self.trail.pop(0)
        # 更新位置，根据角度向不同方向移动
        self.x += self.dx
        self.y += self.dy
    
    def draw(self, screen):
        """绘制火球和拖尾效果"""
        # 绘制拖尾
        for i, (tx, ty) in enumerate(self.trail):
            alpha = int(255 * (i / len(self.trail)))
            trail_radius = int(self.radius * (i / len(self.trail)))
            pygame.draw.circle(screen, (self.color[0], self.color[1], self.color[2], alpha), 
                              (tx, ty), trail_radius)
        # 绘制火球主体
        pygame.draw.circle(screen, self.color, (self.x, self.y), self.radius)
        # 添加发光效果
        glow_surface = pygame.Surface((self.radius * 4, self.radius * 4), pygame.SRCALPHA)
        pygame.draw.circle(glow_surface, (255, 165, 0, 50), 
                          (self.radius * 2, self.radius * 2), self.radius * 2)
        screen.blit(glow_surface, (self.x - self.radius * 2, self.y - self.radius * 2))


class Tornado(pygame.sprite.Sprite):
    """旋风类"""
    def __init__(self, x, y):
        super().__init__()
        self.x = x
        self.y = y
        self.radius = 150  # 扩大半径到原来的3倍
        self.lifetime = 60  # 持续1秒（60fps）
        self.color = (135, 206, 250)
        self.rotation = 0  # 旋转角度
        self.particles = []  # 粒子效果
        self.max_particles = 40  # 增加粒子数量，匹配更大的半径
    
    def update(self):
        """更新旋风状态"""
        self.lifetime -= 1
        self.rotation += 5  # 旋转速度
        
        # 生成粒子
        if random.random() < 0.5:
            particle = {
                'x': self.x + random.randint(-self.radius, self.radius),
                'y': self.y + random.randint(-self.radius, self.radius),
                'vx': random.uniform(-1, 1),
                'vy': random.uniform(-1, 1),
                'life': 30,
                'max_life': 30
            }
            self.particles.append(particle)
        
        # 更新粒子
        for particle in self.particles[:]:
            particle['x'] += particle['vx']
            particle['y'] += particle['vy']
            particle['life'] -= 1
            if particle['life'] <= 0:
                self.particles.remove(particle)
        
        # 限制粒子数量
        if len(self.particles) > self.max_particles:
            self.particles = self.particles[-self.max_particles:]
    
    def draw(self, screen):
        """绘制旋风和粒子效果"""
        alpha = int(255 * (self.lifetime / 60))
        
        # 绘制旋转的旋风主体
        tornado_surface = pygame.Surface((self.radius * 2, self.radius * 2), pygame.SRCALPHA)
        
        # 绘制多层旋转环
        for i in range(5):
            ring_radius = self.radius * (0.5 + i * 0.1)
            ring_alpha = int(alpha * (1 - i * 0.15))
            ring_color = (self.color[0], self.color[1], self.color[2], ring_alpha)
            pygame.draw.circle(tornado_surface, ring_color, (self.radius, self.radius), ring_radius, 2)
        
        # 绘制旋转的线条
        for i in range(8):
            angle = self.rotation + i * 45
            end_x = self.radius + self.radius * 0.8 * math.cos(math.radians(angle))
            end_y = self.radius + self.radius * 0.8 * math.sin(math.radians(angle))
            pygame.draw.line(tornado_surface, (self.color[0], self.color[1], self.color[2], alpha), 
                          (self.radius, self.radius), (int(end_x), int(end_y)), 1)
        
        screen.blit(tornado_surface, (self.x - self.radius, self.y - self.radius))
        
        # 绘制粒子效果
        for particle in self.particles:
            particle_alpha = int(255 * (particle['life'] / particle['max_life']))
            particle_size = int(3 * (particle['life'] / particle['max_life']))
            pygame.draw.circle(screen, (self.color[0], self.color[1], self.color[2], particle_alpha),
                              (int(particle['x']), int(particle['y'])), particle_size)


# 主程序入口
if __name__ == "__main__":
    game = GameEngine()
    game.run()
