#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
网络摄像头图像捕获程序
从配置文件读取摄像头URL，按指定间隔捕获图像并保存到本地
"""

import cv2
import threading
import time
import os
import sys
from datetime import datetime
import json
import re
from urllib.parse import urlparse
from concurrent.futures import ThreadPoolExecutor
from queue import Queue
import shutil


class CameraCapture:
    """摄像头图像捕获器"""
    
    # 预编译正则表达式
    _IP_PATTERN = re.compile(r'\b(?:\d{1,3}\.){3}\d{1,3}\b')
    
    def __init__(self, camera_urls, save_root_dir="captured_images", capture_interval=1.0, 
                 jpeg_quality=75, resize_width=0, resize_height=0, min_free_space_gb=5.0,
                 frame_failure_reconnect_threshold=5, reconnect_interval=5.0):
        """
        初始化捕获器
        :param camera_urls: 摄像头URL列表
        :param save_root_dir: 图像保存根目录
        :param capture_interval: 捕获间隔（秒）
        :param jpeg_quality: JPEG图片质量 (1-100)，推荐60-85
        :param resize_width: 缩放宽度，0表示不缩放
        :param resize_height: 缩放高度，0表示不缩放
        :param min_free_space_gb: 最小剩余磁盘空间(GB)，低于此值停止保存
        """
        self.camera_urls = camera_urls
        self.save_root_dir = save_root_dir
        self.capture_interval = capture_interval
        self.jpeg_quality = max(1, min(100, jpeg_quality))  # 限制在1-100
        self.resize_width = resize_width
        self.resize_height = resize_height
        self.min_free_space_gb = min_free_space_gb
        self.frame_failure_reconnect_threshold = max(1, int(frame_failure_reconnect_threshold))
        self.reconnect_interval = max(0.5, float(reconnect_interval))
        self.is_running = False
        self.capture_threads = []
        self.disk_space_ok = True  # 磁盘空间是否充足
        self.last_disk_check_time = 0  # 上次检查磁盘空间的时间
        
        # JPEG编码参数（预生成，避免重复创建）
        self.jpeg_encode_params = [cv2.IMWRITE_JPEG_QUALITY, self.jpeg_quality]
        
        # 异步文件写入线程池（最多4个线程）
        self.write_executor = ThreadPoolExecutor(max_workers=4, thread_name_prefix="FileWriter")
        
        # IP地址缓存
        self.ip_cache = {}
        
        # 创建保存根目录
        if not os.path.exists(save_root_dir):
            os.makedirs(save_root_dir)
            print(f"[信息] 创建图像保存根目录: {save_root_dir}")
        print(f"[信息] 捕获间隔: {capture_interval}秒")
        print(f"[信息] JPEG质量: {self.jpeg_quality}%")
        print(f"[信息] 最小剩余空间: {min_free_space_gb}GB")
        if resize_width > 0 and resize_height > 0:
            print(f"[信息] 图片缩放: {resize_width}x{resize_height}")
    
    def _extract_ip_from_url(self, url):
        """
        从URL中提取IP地址
        :param url: RTSP/HTTP URL
        :return: IP地址字符串
        """
        try:
            # 使用urlparse解析URL
            parsed = urlparse(url)
            # 获取hostname（可能包含端口）
            hostname = parsed.hostname
            if hostname:
                return hostname
            
            # 备用方法：使用预编译的正则表达式
            # 匹配 IP:port 或 @IP:port 格式
            match = self._IP_PATTERN.search(url)
            if match:
                return match.group(0)
        except Exception as e:
            print(f"[警告] 无法从URL提取IP: {url}, 错误: {e}")
        
        return "unknown"
    
    def _check_disk_space(self):
        """
        检查磁盘剩余空间是否充足
        :return: (是否充足, 剩余空间GB, 总空间GB)
        """
        try:
            stat = shutil.disk_usage(self.save_root_dir)
            free_gb = stat.free / (1024 ** 3)  # 转换为GB
            total_gb = stat.total / (1024 ** 3)
            used_gb = stat.used / (1024 ** 3)
            
            is_ok = free_gb >= self.min_free_space_gb
            return is_ok, free_gb, total_gb, used_gb
        except Exception as e:
            print(f"[错误] 检查磁盘空间失败: {e}")
            return True, 0, 0, 0  # 检查失败时默认允许继续
    
    def _try_connect(self, url, max_attempts=3):
        """尝试连接到摄像头"""
        for attempt in range(max_attempts):
            try:
                cap = cv2.VideoCapture(url)
                if cap.isOpened():
                    # 优化VideoCapture参数
                    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # 最小缓冲区，获取最新帧
                    cap.set(cv2.CAP_PROP_FPS, 15)  # 降低帧率减少带宽
                    
                    ret, frame = cap.read()
                    if ret and frame is not None:
                        print(f"[成功] 连接到摄像头: {url}")
                        return cap
                cap.release()
            except Exception as e:
                pass
            time.sleep(0.5)
        return None
    
    def _reconnect_camera(self, camera_id, camera_ip, url):
        while self.is_running:
            print(f"[重连] 摄像头 {camera_id} ({camera_ip}) 正在尝试重连...")
            cap = self._try_connect(url)
            if cap:
                print(f"[重连成功] 摄像头 {camera_id} ({camera_ip}) 已恢复连接")
                return cap
            print(f"[重连失败] 摄像头 {camera_id} ({camera_ip})，将在 {self.reconnect_interval}秒后重试")
            time.sleep(self.reconnect_interval)
        return None
    
    def _async_save_image(self, filepath, frame, file_info):
        """异步保存图像（在线程池中执行）"""
        try:
            cv2.imwrite(filepath, frame, self.jpeg_encode_params)
            file_size = os.path.getsize(filepath) / 1024
            print(f"[保存] {file_info} ({file_size:.1f}KB)")
        except Exception as e:
            print(f"[错误] 保存图像失败 {filepath}: {e}")
    
    def _capture_from_camera(self, camera_id, url):
        """从单个摄像头持续捕获图像"""
        print(f"[启动] 开始捕获摄像头 {camera_id}: {url}")
        
        # 从URL提取IP地址（使用缓存）
        if url not in self.ip_cache:
            self.ip_cache[url] = self._extract_ip_from_url(url)
        camera_ip = self.ip_cache[url]
        print(f"[信息] 摄像头IP: {camera_ip}")
        
        cap = self._try_connect(url)
        if not cap:
            print(f"[失败] 无法连接到摄像头: {url}")
            return
        
        last_capture_time = time.time()
        current_date = None
        camera_dir = None
        created_dirs = set()  # 已创建的目录缓存
        consecutive_failures = 0
        
        # 休眠间隔：使用更精确的检查频率
        # 对于短间隔使用更频繁的检查，对于长间隔减少CPU占用
        sleep_interval = min(0.02, self.capture_interval / 50)  # 最多20ms，最少为间隔的1/50
        
        try:
            while self.is_running:
                current_time = time.time()
                time_elapsed = current_time - last_capture_time
                
                # 只有满足完整间隔时才读取和保存
                if time_elapsed >= self.capture_interval:
                    # 立即更新last_capture_time并获取时间戳，确保时间准确性
                    capture_start_time = time.time()
                    last_capture_time = capture_start_time
                    
                    # 同时获取datetime用于文件名（确保文件名时间与实际捕获时间一致）
                    now = datetime.now()
                    date_str = now.strftime("%Y-%m-%d")
                    time_str = now.strftime("%H%M%S%f")[:-3]  # 精确到毫秒
                    
                    # 清空缓冲区：使用grab()快速跳过所有旧帧，只解码最新帧
                    # grab()不解码，速度很快；retrieve()解码最后一帧
                    grabbed_count = 0
                    grab_start = time.time()
                    # 限制清空时间最多0.5秒，防止阻塞过久
                    while grabbed_count < 200 and (time.time() - grab_start) < 0.5:
                        if not cap.grab():  # grab()只读取不解码
                            break
                        grabbed_count += 1
                    
                    grab_duration = time.time() - grab_start
                    
                    # 解码最后一帧（最新的画面）
                    ret, frame = cap.retrieve()
                    if grabbed_count > 10:  # 只有跳过较多帧时才打印
                        print(f"[警告] 摄像头 {camera_id} 缓冲区积累了 {grabbed_count} 帧（耗时{grab_duration*1000:.0f}ms）")
                    
                    if not ret or frame is None:
                        consecutive_failures += 1
                        print(f"[警告] 摄像头 {camera_id} ({camera_ip}) 读取帧失败 (连续{consecutive_failures}次)")
                        if consecutive_failures < self.frame_failure_reconnect_threshold:
                            continue
                        print(f"[警告] 摄像头 {camera_id} ({camera_ip}) 连续读取帧失败次数达到阈值 {self.frame_failure_reconnect_threshold}，开始重连...")
                        cap.release()
                        cap = self._reconnect_camera(camera_id, camera_ip, url)
                        if not cap:
                            print(f"[错误] 摄像头 {camera_id} ({camera_ip}) 自动重连失败，停止捕获")
                            break
                        consecutive_failures = 0
                        last_capture_time = time.time()
                        continue
                    else:
                        consecutive_failures = 0
                    
                    # 如果日期变了，创建新的日期文件夹
                    if date_str != current_date:
                        current_date = date_str
                        camera_dir = os.path.join(self.save_root_dir, date_str, camera_ip)
                    
                    # 使用try-except代替exists检查（更快）
                    if camera_dir not in created_dirs:
                        try:
                            os.makedirs(camera_dir, exist_ok=True)
                            created_dirs.add(camera_dir)
                            print(f"[信息] 创建目录: {camera_dir}")
                        except FileExistsError:
                            created_dirs.add(camera_dir)
                    
                    # 如果需要缩放
                    save_frame = frame
                    if self.resize_width > 0 and self.resize_height > 0:
                        save_frame = cv2.resize(frame, (self.resize_width, self.resize_height))
                    
                    # 文件名格式: IP_时间.jpg（包含毫秒）
                    filename = f"{camera_ip}_{time_str}.jpg"
                    filepath = os.path.join(camera_dir, filename)
                    file_info = f"{date_str}/{camera_ip}/{filename}"
                    
                    # 定期检查磁盘空间（每60秒检查一次，避免频繁IO）
                    current_check_time = time.time()
                    if current_check_time - self.last_disk_check_time >= 60:
                        self.last_disk_check_time = current_check_time
                        is_ok, free_gb, total_gb, used_gb = self._check_disk_space()
                        
                        if not is_ok and self.disk_space_ok:
                            # 第一次检测到空间不足
                            print(f"\n{'='*60}")
                            print(f"[警告] 磁盘空间不足！")
                            print(f"[警告] 剩余空间: {free_gb:.2f}GB / 总空间: {total_gb:.2f}GB (已用: {used_gb:.2f}GB)")
                            print(f"[警告] 最小要求: {self.min_free_space_gb}GB")
                            print(f"[警告] 停止保存图片，继续监控摄像头...")
                            print(f"{'='*60}\n")
                            self.disk_space_ok = False
                        elif is_ok and not self.disk_space_ok:
                            # 空间恢复充足
                            print(f"\n{'='*60}")
                            print(f"[恢复] 磁盘空间已恢复充足")
                            print(f"[恢复] 剩余空间: {free_gb:.2f}GB / 总空间: {total_gb:.2f}GB")
                            print(f"[恢复] 恢复保存图片...")
                            print(f"{'='*60}\n")
                            self.disk_space_ok = True
                        elif is_ok:
                            # 空间正常，每次检查时显示一次
                            print(f"[磁盘] 剩余空间: {free_gb:.2f}GB / {total_gb:.2f}GB (已用: {used_gb:.2f}GB, {used_gb/total_gb*100:.1f}%)")
                    
                    # 计算整个捕获流程的耗时
                    total_processing_time = time.time() - capture_start_time
                    
                    # 打印详细的性能监控信息
                    print(f"[截图] 摄像头 {camera_id} ({camera_ip}) | 间隔: {time_elapsed:.2f}s | 处理耗时: {total_processing_time*1000:.0f}ms | 缓冲帧: {grabbed_count}")
                    
                    # 只有在磁盘空间充足时才保存图像
                    if self.disk_space_ok:
                        # 异步保存图像（不阻塞捕获线程）
                        self.write_executor.submit(self._async_save_image, filepath, save_frame.copy(), file_info)
                    else:
                        # 磁盘空间不足，跳过保存
                        pass  # 已经在检查时打印过警告
                else:
                    # 未到捕获时间，清空缓冲区并休眠等待
                    # 定期清空缓冲区，防止帧积累
                    try:
                        if not cap.grab():  # 快速丢弃一帧
                            # grab失败可能是断流，尝试读取一帧来验证连接
                            ret, _ = cap.read()
                            if not ret:
                                consecutive_failures += 1
                                print(f"[警告] 摄像头 {camera_id} ({camera_ip}) 连接异常 (连续{consecutive_failures}次)")
                                if consecutive_failures >= self.frame_failure_reconnect_threshold:
                                    print(f"[警告] 摄像头 {camera_id} ({camera_ip}) 连续连接异常次数达到阈值 {self.frame_failure_reconnect_threshold}，开始重连...")
                                    cap.release()
                                    cap = self._reconnect_camera(camera_id, camera_ip, url)
                                    if not cap:
                                        print(f"[错误] 摄像头 {camera_id} ({camera_ip}) 自动重连失败")
                                        break
                                    consecutive_failures = 0
                                    last_capture_time = time.time()  # 重连后重置时间
                    except Exception as e:
                        print(f"[错误] 摄像头 {camera_id} grab异常: {e}")
                    
                    time.sleep(sleep_interval)
        
        except Exception as e:
            print(f"[错误] 摄像头 {camera_id} ({camera_ip}) 捕获异常: {e}")
        finally:
            if cap is not None:
                cap.release()
            print(f"[停止] 摄像头 {camera_id} ({camera_ip}) 已停止捕获")
    
    def start_capture(self):
        """开始捕获所有摄像头"""
        if self.is_running:
            print("[警告] 捕获已在运行中")
            return
        
        self.is_running = True
        print(f"[启动] 开始从 {len(self.camera_urls)} 个摄像头捕获图像")
        
        # 为多个摄像头添加交错延迟，避免同时截图造成IO峰值
        stagger_delay = 0
        if len(self.camera_urls) > 1:
            # 将捕获时间均匀分散在整个间隔内
            stagger_delay = self.capture_interval / len(self.camera_urls)
            print(f"[优化] 多摄像头交错启动，延迟间隔: {stagger_delay:.2f}秒")
        
        for i, url in enumerate(self.camera_urls):
            thread = threading.Thread(
                target=self._capture_from_camera_with_delay,
                args=(i + 1, url, i * stagger_delay),
                daemon=True
            )
            thread.start()
            self.capture_threads.append(thread)
        
        print("[信息] 所有捕获线程已启动")
    
    def _capture_from_camera_with_delay(self, camera_id, url, initial_delay):
        """带初始延迟的摄像头捕获（用于多摄像头交错启动）"""
        if initial_delay > 0:
            print(f"[延迟] 摄像头 {camera_id} 将在 {initial_delay:.2f}秒后开始捕获")
            time.sleep(initial_delay)
        self._capture_from_camera(camera_id, url)
    
    def stop_capture(self):
        """停止捕获"""
        print("[停止] 正在停止所有捕获线程...")
        self.is_running = False
        
        for thread in self.capture_threads:
            thread.join(timeout=2)
        
        self.capture_threads.clear()
        
        # 等待所有文件写入完成
        print("[等待] 正在完成剩余的文件写入...")
        self.write_executor.shutdown(wait=True)
        print("[完成] 所有捕获线程已停止")


def get_resource_path(relative_path):
    """获取资源文件的绝对路径（兼容PyInstaller打包）"""
    try:
        # PyInstaller创建临时文件夹，将路径存储在_MEIPASS中
        base_path = sys._MEIPASS
    except AttributeError:
        # 未打包时，使用脚本所在目录
        base_path = os.path.dirname(os.path.abspath(__file__))
    
    return os.path.join(base_path, relative_path)


def load_config(config_file="config.json"):
    """加载配置文件"""
    # 获取配置文件的正确路径（兼容打包后）
    config_path = get_resource_path(config_file)
    
    if os.path.exists(config_path):
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"[警告] 加载配置文件失败: {e}")
    else:
        print(f"[警告] 配置文件不存在: {config_path}")
    return {}


def main():
    """主函数"""
    print("=" * 60)
    print("网络摄像头图像捕获系统")
    print("=" * 60)
    
    # 加载配置
    config = load_config()
    camera_urls = config.get("camera_urls", [])
    save_root_dir = config.get("save_root_dir", "captured_images")
    capture_interval = config.get("capture_interval", 1.0)
    jpeg_quality = config.get("jpeg_quality", 75)
    resize_width = config.get("resize_width", 0)
    resize_height = config.get("resize_height", 0)
    min_free_space_gb = config.get("min_free_space_gb", 5.0)
    frame_failure_reconnect_threshold = config.get("frame_failure_reconnect_threshold", 5)
    reconnect_interval = config.get("reconnect_interval", 5.0)
    
    # 检查配置
    if not camera_urls:
        print("\n[错误] 配置文件中未找到摄像头URL")
        print("[提示] 请在config.json的camera_urls中添加摄像头URL")
        print("\n示例配置：")
        print('{')
        print('  "camera_urls": [')
        print('    "rtsp://admin:@192.168.10.10:554/"')
        print('  ],')
        print('  "save_root_dir": "G:/work/eggNest/camera/images"')
        print('}')
        return
    
    print(f"\n[配置] 图像保存根目录: {save_root_dir}")
    print(f"[配置] 摄像头数量: {len(camera_urls)}")
    print(f"[配置] 捕获间隔: {capture_interval}秒")
    print(f"[配置] JPEG质量: {jpeg_quality}% (1-100)")
    print(f"[配置] 最小剩余空间: {min_free_space_gb}GB")
    print(f"[配置] 连续取帧失败阈值: {frame_failure_reconnect_threshold}")
    print(f"[配置] 重连间隔: {reconnect_interval}秒")
    if resize_width > 0 and resize_height > 0:
        print(f"[配置] 分辨率缩放: {resize_width}x{resize_height}")
    else:
        print(f"[配置] 分辨率: 原始分辨率")
    print(f"[配置] 文件夹结构: {save_root_dir}/日期/摄像头IP/")
    print(f"[配置] 文件命名格式: 摄像头IP_时间.jpg")
    
    # 显示要捕获的摄像头
    print("\n[摄像头列表]")
    for i, url in enumerate(camera_urls, 1):
        print(f"  {i}. {url}")
    
    # 测试连接
    print("\n[测试连接] 正在测试摄像头连接...")
    temp_capturer = CameraCapture(camera_urls=[], save_root_dir=save_root_dir, 
                                   capture_interval=capture_interval,
                                   jpeg_quality=jpeg_quality,
                                   resize_width=resize_width,
                                   resize_height=resize_height,
                                   min_free_space_gb=min_free_space_gb,
                                   frame_failure_reconnect_threshold=frame_failure_reconnect_threshold,
                                   reconnect_interval=reconnect_interval)
    valid_urls = []
    
    for url in camera_urls:
        print(f"  测试: {url}")
        cap = temp_capturer._try_connect(url, max_attempts=2)
        if cap:
            valid_urls.append(url)
            print(f"  ✅ 连接成功")
            cap.release()
        else:
            print(f"  ❌ 连接失败")
    
    if not valid_urls:
        print("\n[错误] 无法连接到任何摄像头")
        print("[提示] 请检查:")
        print("  1. 摄像头URL是否正确")
        print("  2. 网络连接是否正常")
        print("  3. 用户名密码是否正确")
        return
    
    print(f"\n[成功] 成功连接到 {len(valid_urls)}/{len(camera_urls)} 个摄像头")
    
    # 开始捕获
    capturer = CameraCapture(camera_urls=valid_urls, 
                             save_root_dir=save_root_dir, 
                             capture_interval=capture_interval,
                             jpeg_quality=jpeg_quality,
                             resize_width=resize_width,
                             resize_height=resize_height,
                             min_free_space_gb=min_free_space_gb,
                             frame_failure_reconnect_threshold=frame_failure_reconnect_threshold,
                             reconnect_interval=reconnect_interval)
    capturer.start_capture()
    
    # 运行直到用户中断
    try:
        print("\n[运行中] 正在捕获图像，按 Ctrl+C 停止...")
        print(f"[提示] 图片保存位置: {save_root_dir}/日期/摄像头IP/")
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n\n[中断] 用户请求停止...")
    finally:
        capturer.stop_capture()
        print("\n[完成] 程序已退出")


if __name__ == "__main__":
    main()
