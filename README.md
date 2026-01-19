# 手势魔法球大作战

## 项目概述
手势魔法球大作战是一款基于Python和Pygame开发的实时手势控制游戏。玩家可以通过手势识别系统控制游戏角色，释放各种魔法技能来消灭陨石，保卫宇宙安全。

## 功能特点

- 🎯 **实时手势识别**：使用OpenCV和自定义算法实现三种手势的实时识别
- ✊ **握拳**：发射火球攻击陨石
- 🖐️ **张开手**：生成护盾防御
- 👉 **食指画圈**：触发旋风清除范围内陨石
- 📱 **真实摄像头支持**：使用电脑摄像头捕获手势
- ⌨️ **键盘备用控制**：支持键盘操作作为备用方案
- ⬆️ **动态难度**：随着关卡提升，陨石数量和速度增加
- 🎵 **音效系统**：包含背景音乐和各种游戏音效
- 💖 **生命值系统**：初始3条命，被陨石击中减命
- 📊 **得分系统**：消灭不同陨石获得不同分数

## 安装说明

### 系统要求
- Python 3.13
- 支持OpenCV的摄像头设备
- 操作系统：Windows 10/11，macOS，Linux

### 依赖库安装

1. 克隆或下载项目到本地
2. 打开命令行，进入项目目录
3. 安装所需依赖：

```bash
py -3.13 -m pip install pygame opencv-python numpy
```

## 运行方式

在项目目录下执行以下命令：

```bash
py -3.13 game_core/game_engine.py
```

## 游戏控制

### 手势控制
| 手势 | 动作 | 效果 |
|------|------|------|
| ✊ 握拳 | 发射火球 | 直线发射火球，消灭单个陨石（+10分） |
| 🖐️ 张开手 | 生成护盾 | 圆形护盾，反弹陨石（+5分） |
| 👉 食指画圈 | 触发旋风 | 大范围清除，持续1秒（+15分） |

### 键盘控制
| 按键 | 效果 |
|------|------|
| 空格键 | 开始/重新开始游戏 |
| ESC | 退出游戏 |
| F | 发射火球 |
| S | 生成护盾 |
| T | 触发旋风 |

## 游戏规则

1. 游戏开始时，玩家拥有3条生命值
2. 陨石从屏幕顶部随机生成，向下移动
3. 使用手势或键盘释放技能消灭陨石
4. 每消灭一个陨石获得相应分数：
   - 火球消灭：10分
   - 护盾反弹：5分
   - 旋风清除：15分
5. 每获得100分，游戏等级提升一级
6. 等级提升后，陨石生成速度和移动速度增加
7. 当生命值降至0时，游戏结束

## 项目结构

```
Gesture_Magic_Ball_Battle/
├── game_core/              # 游戏核心代码
│   ├── game_engine.py      # 游戏主引擎
│   └── sound_manager.py    # 音效管理
├── gesture_recognition/    # 手势识别模块
│   ├── __init__.py
│   └── hand_gesture_recognizer.py  # 手势识别器
├── resources/              # 资源文件
│   └── sounds/             # 音效文件
│       ├── background.wav  # 背景音乐
│       ├── collision.wav   # 碰撞音效
│       ├── fireball.wav    # 火球音效
│       ├── game_over.wav   # 游戏结束音效
│       ├── level_up.wav    # 升级音效
│       ├── shield.wav      # 护盾音效
│       └── tornado.wav     # 旋风音效
├── generate_sounds.py      # 音效生成脚本
└── README.md               # 项目说明文档
```

## 依赖库

| 库名 | 版本 | 用途 |
|------|------|------|
| pygame | 2.6.1 | 游戏开发框架 |
| opencv-python | 4.12.0.88 | 摄像头捕获和图像处理 |
| numpy | 2.2.6 | 数值计算和数组处理 |

## 开发环境

- 推荐IDE：VS Code, PyCharm
- Python版本：3.13
- 操作系统：Windows 10/11

## 技术细节

### 手势识别算法
项目使用基于肤色检测和轮廓分析的自定义手势识别算法：
1. 肤色检测：结合HSV和YCrCb颜色空间
2. 轮廓提取：查找最大轮廓作为手部区域
3. 凸包和凸缺陷分析：识别手指数量和手势类型
4. 轨迹分析：检测食指画圈动作

#### 具体手势判断逻辑

##### 1. ✊ 握拳手势（FIST）
**判断条件**：
- 凸缺陷数量为0（没有明显的手指张开）
- 轮廓圆度 > 0.4（接近圆形）
- 手掌面积与周长比例符合握拳特征

**实现细节**：
```python
# 计算轮廓圆度
perimeter = cv2.arcLength(max_contour, True)
circularity = 4 * np.pi * contour_area / (perimeter * perimeter) if perimeter > 0 else 0

# 握拳判断条件
if finger_count == 0 and circularity > 0.4:
    gesture = GestureType.FIST
```

##### 2. 🖐️ 张开手手势（OPEN_HAND）
**判断条件**：
- 凸缺陷数量 ≥ 2（至少2个手指张开）
- 手掌面积和周长比例符合张开手特征

**实现细节**：
```python
# 计算有效凸缺陷数量（手指数量）
finger_count = 0
for i in range(defects.shape[0]):
    s, e, f, d = defects[i, 0]
    # 计算角度和深度
    angle = self._calculate_angle(start, far, end)
    depth = d / 256.0
    # 有效缺陷条件
    if 20 <= angle <= 110 and depth > length_threshold and 5 < distance < 150:
        finger_count += 1

# 张开手判断条件
if finger_count >= 2:
    gesture = GestureType.OPEN_HAND
```

##### 3. 👉 食指画圈手势（INDEX_CIRCLE）
**判断条件**：
- 手部中心轨迹形成圆形
- 轨迹总移动距离 > 80像素
- 轨迹宽高比 > 0.5（接近正方形）
- 轨迹圆度 > 0.3（接近圆形）
- 轨迹凸包面积 > 200像素²

**实现细节**：
```python
# 计算轨迹特征
total_distance = sum(np.sqrt(dx*dx + dy*dy) for dx, dy in trajectory_deltas)
width = max_x - min_x
height = max_y - min_y
aspect_ratio = min(width, height) / max(width, height) if max(width, height) > 0 else 0
circularity = 4 * np.pi * hull_area / (perimeter * perimeter) if perimeter > 0 else 0

# 画圈手势判断条件
if (total_distance > 80 and 
    aspect_ratio > 0.5 and 
    circularity > 0.3 and 
    hull_area > 200):
    gesture = GestureType.INDEX_CIRCLE
```

### 游戏性能优化
- 碰撞检测使用距离平方比较，避免开方运算
- 定期清理超出屏幕的游戏元素
- 手势识别加入冷却机制，避免重复触发

## 常见问题

### 问题1：摄像头无法打开
**解决方案**：
- 确保摄像头已连接并正常工作
- 检查是否有其他程序占用摄像头
- 尝试重启电脑后再运行游戏

### 问题2：手势识别不准确
**解决方案**：
- 确保光线充足，避免背光
- 将手放在摄像头正前方，距离适中（约30-50cm）
- 确保背景简洁，避免复杂图案

### 问题3：游戏卡顿
**解决方案**：
- 关闭其他占用CPU和内存的程序
- 降低游戏窗口大小（可修改game_engine.py中的screen_width和screen_height）

## 未来计划

- [ ] 支持更多手势类型
- [ ] 增加游戏角色和更多魔法技能
- [ ] 实现多人对战模式
- [ ] 添加游戏存档功能
- [ ] 优化手势识别算法，提高准确性
- [ ] 支持移动端设备

## 联系方式

如果您有任何问题或建议，欢迎联系开发者。

南开大学_软件工程_2412564_肖天任
tel：18573158445

享受游戏！🎮✨