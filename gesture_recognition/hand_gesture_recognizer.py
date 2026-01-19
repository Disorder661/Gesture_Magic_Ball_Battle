import cv2
import numpy as np
from enum import Enum

class GestureType(Enum):
    FIST = 1          # 握拳手势
    OPEN_HAND = 2     # 五指张开
    INDEX_CIRCLE = 3  # 食指画圈
    UNKNOWN = 4       # 未知手势

class HandGestureRecognizer:
    def __init__(self):
        # 手动实现简单的手势识别，不依赖MediaPipe Solutions API
        self.prev_index_tip = None
        self.circle_detected = False
        self.circle_counter = 0
        self.last_gesture = GestureType.UNKNOWN
        self.gesture_cooldown = 0  # 手势识别冷却时间，避免重复触发
        
        # 用于肤色检测的HSV范围（多个范围，增加鲁棒性）
        self.skin_ranges = [
            (np.array([0, 20, 70], dtype=np.uint8), np.array([20, 255, 255], dtype=np.uint8)),  # 正常肤色
            (np.array([170, 20, 70], dtype=np.uint8), np.array([180, 255, 255], dtype=np.uint8)),  # 偏红肤色
            (np.array([0, 20, 50], dtype=np.uint8), np.array([20, 200, 255], dtype=np.uint8))  # 较暗环境下的肤色
        ]
        
        # 手部追踪相关
        self.hand_center_history = []
        self.max_history_len = 20
        self.hand_detected = False
        
        # 滤波参数
        self.gesture_smoothing = 0
        self.smoothing_threshold = 3
    
    def recognize_gesture(self, image):
        # 处理冷却时间
        if self.gesture_cooldown > 0:
            self.gesture_cooldown -= 1
            return GestureType.UNKNOWN, image, None
        
        gesture = GestureType.UNKNOWN
        
        # 手动实现手势识别逻辑
        detected_gesture = self._simple_gesture_recognition(image)
        
        # 滤波和平滑处理：降低阈值，提高响应速度
        if detected_gesture != GestureType.UNKNOWN:
            if detected_gesture == self.last_gesture:
                self.gesture_smoothing += 1
            else:
                self.gesture_smoothing = 0
        else:
            self.gesture_smoothing = 0
        
        # 降低平滑阈值到2，提高响应速度
        if self.gesture_smoothing >= 2:
            gesture = detected_gesture
            self.last_gesture = gesture
            self.gesture_cooldown = 5  # 减少冷却时间到约83ms，提高响应速度
            self.gesture_smoothing = 0  # 重置平滑计数器
        elif detected_gesture != GestureType.UNKNOWN:
            # 即使没有达到平滑阈值，也可以直接返回，提高灵敏度
            gesture = detected_gesture
            self.last_gesture = gesture
            self.gesture_cooldown = 5
        elif detected_gesture == GestureType.UNKNOWN:
            # 保持上次手势一段时间，增加连续性
            if self.gesture_smoothing > -3:
                self.gesture_smoothing -= 1
            else:
                self.last_gesture = GestureType.UNKNOWN
                self.gesture_smoothing = 0
        
        return gesture, image, None
    
    def _simple_gesture_recognition(self, image):
        # 1. 肤色检测优化：结合HSV和YCrCb颜色空间
        
        # 转换为HSV颜色空间
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        
        # 转换为YCrCb颜色空间（对肤色检测更鲁棒）
        ycrcb = cv2.cvtColor(image, cv2.COLOR_BGR2YCrCb)
        
        # 多范围肤色检测，增加鲁棒性
        masks = []
        
        # HSV肤色检测
        for lower, upper in self.skin_ranges:
            masks.append(cv2.inRange(hsv, lower, upper))
        
        # YCrCb肤色检测（更适合肤色检测）
        lower_ycrcb = np.array([0, 133, 77], dtype=np.uint8)
        upper_ycrcb = np.array([255, 173, 127], dtype=np.uint8)
        masks.append(cv2.inRange(ycrcb, lower_ycrcb, upper_ycrcb))
        
        # 合并所有肤色检测结果
        mask = masks[0]
        for i in range(1, len(masks)):
            mask = cv2.bitwise_or(mask, masks[i])
        
        # 形态学操作优化，先开运算去除噪声，再闭运算填充孔洞
        kernel_small = np.ones((3,3), np.uint8)
        kernel_large = np.ones((5,5), np.uint8)  # 减小核大小，提高细节保留
        
        # 开运算去除小噪声
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel_small, iterations=1)  # 减少迭代次数
        
        # 闭运算填充手部内部孔洞
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel_large, iterations=1)  # 减少迭代次数
        
        # 高斯模糊平滑边缘
        mask = cv2.GaussianBlur(mask, (5,5), 0)
        
        # 调试：显示肤色检测结果
        # cv2.imshow('Skin Mask', mask)
        # cv2.waitKey(1)
        
        # 查找轮廓
        contours, _ = cv2.findContours(mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
        
        if len(contours) > 0:
            # 找到面积最大的几个轮廓，选择最可能是手的轮廓
            sorted_contours = sorted(contours, key=cv2.contourArea, reverse=True)
            
            # 遍历前3个最大的轮廓，寻找最可能是手的轮廓
            for contour in sorted_contours[:3]:
                area = cv2.contourArea(contour)
                
                # 调整面积阈值，使其更适合不同距离的手部
                if 2000 < area < 50000:  # 更宽的面积范围
                    # 计算轮廓的宽高比，手部通常是宽高比接近1的形状
                    x, y, w, h = cv2.boundingRect(contour)
                    aspect_ratio = w / float(h) if h > 0 else 0
                    
                    # 手部的宽高比通常在0.5-1.5之间
                    if 0.5 < aspect_ratio < 1.5:
                        max_contour = contour
                        break
            
            if 'max_contour' in locals():
                # 绘制轮廓
                cv2.drawContours(image, [max_contour], -1, (0, 255, 0), 2)
                
                # 计算凸包
                hull = cv2.convexHull(max_contour)
                cv2.drawContours(image, [hull], -1, (0, 0, 255), 2)
                
                # 计算凸缺陷
                hull = cv2.convexHull(max_contour, returnPoints=False)
                defects = cv2.convexityDefects(max_contour, hull)
                
                # 检测手势
                detected_gesture = GestureType.UNKNOWN
                
                if defects is not None and len(defects) > 0:
                    # 计算手掌面积，用于判断手指长度阈值
                    contour_area = cv2.contourArea(max_contour)
                    # 动态计算手指长度阈值，基于手掌大小
                    length_threshold = int(contour_area * 0.001)  # 调整为0.1%，更适合不同手掌大小
                    
                    # 计算缺陷数量（用于识别手指数量）
                    finger_count = 0
                    valid_defects = []
                    
                    for i in range(defects.shape[0]):
                        s, e, f, d = defects[i, 0]
                        start = tuple(max_contour[s][0])
                        end = tuple(max_contour[e][0])
                        far = tuple(max_contour[f][0])
                        
                        # 计算缺陷深度（距离）
                        depth = d / 256.0
                        
                        # 计算角度
                        angle = self._calculate_angle(start, far, end)
                        
                        # 计算缺陷两端点之间的距离（手指根部宽度）
                        distance = np.sqrt((start[0] - end[0])**2 + (start[1] - end[1])**2)
                        
                        # 调整过滤条件，更宽松一些，提高识别灵敏度
                        if 20 <= angle <= 110 and depth > length_threshold and 5 < distance < 150:
                            valid_defects.append((start, end, far, depth))
                            finger_count += 1
                            cv2.circle(image, far, 5, (255, 0, 0), -1)
                    
                    # 计算轮廓周长，用于判断是否为拳头
                    perimeter = cv2.arcLength(max_contour, True)
                    circularity = 4 * np.pi * contour_area / (perimeter * perimeter) if perimeter > 0 else 0
                    
                    # 根据手指数量和圆度识别手势
                    if finger_count == 0 and circularity > 0.4:  # 降低圆度阈值，更容易识别握拳
                        # 没有手指张开且轮廓接近圆形，是握拳
                        detected_gesture = GestureType.FIST
                    elif finger_count >= 2:  # 降低到2个手指，更容易识别张开手
                        # 2个或更多手指张开，是五指张开（考虑到可能有手指重叠）
                        detected_gesture = GestureType.OPEN_HAND
                
                # 如果没有检测到手势，尝试检测画圈动作
                if detected_gesture == GestureType.UNKNOWN:
                    detected_gesture = self._detect_circle_gesture(image, max_contour)
                
                return detected_gesture
        
        return GestureType.UNKNOWN
    
    def _calculate_angle(self, a, b, c):
        # 计算三点之间的角度
        ab = np.array([b[0]-a[0], b[1]-a[1]])
        bc = np.array([c[0]-b[0], c[1]-b[1]])
        
        dot_product = np.dot(ab, bc)
        ab_length = np.linalg.norm(ab)
        bc_length = np.linalg.norm(bc)
        
        cos_angle = dot_product / (ab_length * bc_length)
        angle = np.arccos(np.clip(cos_angle, -1.0, 1.0))
        
        return np.degrees(angle)
    
    def _detect_circle_gesture(self, image, contour):
        # 改进的画圈检测：分析手部中心的运动轨迹
        M = cv2.moments(contour)
        if M['m00'] > 0:
            cx = int(M['m10'] / M['m00'])
            cy = int(M['m01'] / M['m00'])
            
            # 绘制手部中心
            cv2.circle(image, (cx, cy), 10, (255, 255, 0), -1)
            
            # 添加当前位置到历史记录
            self.hand_center_history.append((cx, cy))
            # 限制历史记录长度
            if len(self.hand_center_history) > self.max_history_len:
                self.hand_center_history.pop(0)
            
            # 只有当有足够的历史数据时才进行分析
            if len(self.hand_center_history) >= 15:
                # 计算轨迹的总移动距离
                total_distance = 0
                for i in range(1, len(self.hand_center_history)):
                    dx = self.hand_center_history[i][0] - self.hand_center_history[i-1][0]
                    dy = self.hand_center_history[i][1] - self.hand_center_history[i-1][1]
                    total_distance += np.sqrt(dx*dx + dy*dy)
                
                # 计算轨迹的包围盒，用于判断是否为紧凑的圆形轨迹
                x_coords = [p[0] for p in self.hand_center_history]
                y_coords = [p[1] for p in self.hand_center_history]
                
                min_x, max_x = min(x_coords), max(x_coords)
                min_y, max_y = min(y_coords), max(y_coords)
                
                width = max_x - min_x
                height = max_y - min_y
                aspect_ratio = min(width, height) / max(width, height) if max(width, height) > 0 else 0
                
                # 轨迹的面积（凸包面积）
                hull = cv2.convexHull(np.array(self.hand_center_history, dtype=np.int32))
                hull_area = cv2.contourArea(hull)
                
                # 计算轨迹的圆度：4π*面积/(周长²)
                perimeter = cv2.arcLength(np.array(self.hand_center_history, dtype=np.int32), True)
                circularity = 4 * np.pi * hull_area / (perimeter * perimeter) if perimeter > 0 else 0
                
                # 绘制轨迹历史
                for i in range(1, len(self.hand_center_history)):
                    cv2.line(image, self.hand_center_history[i-1], self.hand_center_history[i], (0, 255, 255), 2)
                
                # 画圈检测条件：降低阈值，提高灵敏度
                # 1. 总移动距离足够大，表明有明显的运动
                # 2. 宽高比接近1，表明轨迹是紧凑的
                # 3. 圆度较高，表明轨迹接近圆形
                # 4. 凸包面积与边界框面积比值合理，表明轨迹没有明显的直线段
                if (total_distance > 80 and 
                    aspect_ratio > 0.5 and 
                    circularity > 0.3 and 
                    hull_area > 200):
                    
                    self.circle_counter += 1
                    
                    # 连续检测到圆形轨迹超过3帧，则判定为画圈手势
                    if self.circle_counter > 3:
                        self.circle_detected = True
                        self.circle_counter = 0
                        self.hand_center_history.clear()  # 清空历史，避免重复检测
                        return GestureType.INDEX_CIRCLE
                else:
                    self.circle_counter = 0  # 重置计数
            
            self.prev_index_tip = (cx, cy)
        
        return GestureType.UNKNOWN
    
    def reset(self):
        # 重置手势识别状态
        self.prev_index_tip = None
        self.circle_detected = False
        self.circle_counter = 0
    
    def close(self):
        # 简单手势识别器不需要特殊的关闭操作
        pass
