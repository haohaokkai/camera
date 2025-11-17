#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
网络摄像头扫描和图像捕获程序
支持自动扫描同网段内的网络摄像头，并每秒捕获图像保存到本地
"""

import cv2
import socket
import threading
import time
import os
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
import ipaddress
import json
import re
from urllib.parse import urlparse


class CameraScanner:
    """网络摄像头扫描器"""
    
    def __init__(self, network_range=None, timeout=0.5):
        """
        初始化扫描器
        :param network_range: 网络范围，如 '192.168.1.0/24'
        :param timeout: 连接超时时间（秒）
        """
        self.network_range = network_range or self._get_local_network()
        self.timeout = timeout
        self.camera_ports = [554, 8554, 34567, 37777, 80, 8080, 8000, 88, 5000]  # 常见摄像头端口（包含大华等私有协议端口）
        
    def _get_local_network(self):
        """获取本地网络范围"""
        try:
            # 获取本机IP
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
            s.close()
            
            # 假设是C类网络
            ip_parts = local_ip.split('.')
            network = f"{ip_parts[0]}.{ip_parts[1]}.{ip_parts[2]}.0/24"
            print(f"[信息] 检测到本地网络: {network}")
            return network
        except Exception as e:
            print(f"[警告] 无法检测本地网络: {e}")
            return "192.168.1.0/24"
    
    def _check_port(self, ip, port):
        """检查指定IP的端口是否开放"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(self.timeout)
            result = sock.connect_ex((ip, port))
            sock.close()
            return result == 0
        except:
            return False
    
    def _check_host(self, ip):
        """检查主机是否可能是摄像头"""
        ip_str = str(ip)
        open_ports = []
        
        for port in self.camera_ports:
            if self._check_port(ip_str, port):
                open_ports.append(port)
        
        return (ip_str, open_ports) if open_ports else None
    
    def scan_network(self, max_workers=50):
        """
        扫描网络中的摄像头
        :param max_workers: 最大并发线程数
        :return: 摄像头列表 [(ip, [ports]), ...]
        """
        print(f"[信息] 开始扫描网络: {self.network_range}")
        cameras = []
        
        try:
            network = ipaddress.IPv4Network(self.network_range, strict=False)
            total_ips = network.num_addresses - 2  # 排除网络地址和广播地址
            
            print(f"[信息] 共需扫描 {total_ips} 个IP地址...")
            
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                # 跳过网络地址和广播地址
                futures = {executor.submit(self._check_host, ip): ip 
                          for ip in list(network.hosts())}
                
                completed = 0
                for future in as_completed(futures):
                    completed += 1
                    if completed % 50 == 0:
                        print(f"[进度] 已扫描: {completed}/{total_ips}")
                    
                    result = future.result()
                    if result:
                        ip, ports = result
                        print(f"[发现] 找到可能的摄像头: {ip} - 开放端口: {ports}")
                        cameras.append(result)
            
            print(f"[完成] 扫描完成，共发现 {len(cameras)} 个可能的摄像头")
        except Exception as e:
            print(f"[错误] 扫描网络时出错: {e}")
        
        return cameras


class CameraCapture:
    """摄像头图像捕获器"""
    
    def __init__(self, camera_urls, save_root_dir="captured_images", capture_interval=1.0, 
                 jpeg_quality=75, resize_width=0, resize_height=0):
        """
        初始化捕获器
        :param camera_urls: 摄像头URL列表
        :param save_root_dir: 图像保存根目录
        :param capture_interval: 捕获间隔（秒）
        :param jpeg_quality: JPEG图片质量 (1-100)，推荐60-85
        :param resize_width: 缩放宽度，0表示不缩放
        :param resize_height: 缩放高度，0表示不缩放
        """
        self.camera_urls = camera_urls
        self.save_root_dir = save_root_dir
        self.capture_interval = capture_interval
        self.jpeg_quality = max(1, min(100, jpeg_quality))  # 限制在1-100
        self.resize_width = resize_width
        self.resize_height = resize_height
        self.is_running = False
        self.capture_threads = []
        
        # 创建保存根目录
        if not os.path.exists(save_root_dir):
            os.makedirs(save_root_dir)
            print(f"[信息] 创建图像保存根目录: {save_root_dir}")
        print(f"[信息] 捕获间隔: {capture_interval}秒")
        print(f"[信息] JPEG质量: {self.jpeg_quality}%")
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
            
            # 备用方法：使用正则表达式
            # 匹配 IP:port 或 @IP:port 格式
            ip_pattern = r'\b(?:\d{1,3}\.){3}\d{1,3}\b'
            match = re.search(ip_pattern, url)
            if match:
                return match.group(0)
        except Exception as e:
            print(f"[警告] 无法从URL提取IP: {url}, 错误: {e}")
        
        return "unknown"
    
    def _generate_urls(self, ip, ports):
        """根据IP和端口生成可能的RTSP/HTTP URL"""
        urls = []
        
        # 常见RTSP URL格式
        rtsp_paths = [
            "/",
            "/stream",
            "/live",
            "/h264",
            "/video",
            "/ch0",
            "/ch01",
            "/cam/realmonitor?channel=1&subtype=0",  # 大华主码流
            "/cam/realmonitor?channel=1&subtype=1",  # 大华子码流
            "/Streaming/Channels/1",  # 海康主码流
            "/Streaming/Channels/101",  # 海康子码流
            "/axis-media/media.amp",
            "/onvif1",
            "/stream1",
        ]
        
        # 如果检测到34567或37777端口（大华等私有协议），同时尝试554端口的RTSP
        if 34567 in ports or 37777 in ports:
            print(f"[检测] {ip} 发现私有协议端口，将尝试标准RTSP端口554")
            # 大华摄像头的标准RTSP路径
            urls.extend([
                f"rtsp://{ip}:554/cam/realmonitor?channel=1&subtype=0",
                f"rtsp://{ip}:554/cam/realmonitor?channel=1&subtype=1",
                f"rtsp://{ip}:554/live",
                f"rtsp://{ip}:554/",
            ])
        
        for port in ports:
            if port in [554, 8554]:  # RTSP端口
                for path in rtsp_paths:
                    urls.append(f"rtsp://{ip}:{port}{path}")
            elif port in [80, 8080, 8000, 88, 5000]:  # HTTP端口
                urls.append(f"http://{ip}:{port}/video")
                urls.append(f"http://{ip}:{port}/mjpeg")
        
        return urls
    
    def _try_connect(self, url, max_attempts=3):
        """尝试连接到摄像头"""
        for attempt in range(max_attempts):
            try:
                cap = cv2.VideoCapture(url)
                if cap.isOpened():
                    ret, frame = cap.read()
                    if ret and frame is not None:
                        print(f"[成功] 连接到摄像头: {url}")
                        return cap
                cap.release()
            except Exception as e:
                pass
            time.sleep(0.5)
        return None
    
    def _capture_from_camera(self, camera_id, url):
        """从单个摄像头持续捕获图像"""
        print(f"[启动] 开始捕获摄像头 {camera_id}: {url}")
        
        # 从URL提取IP地址
        camera_ip = self._extract_ip_from_url(url)
        print(f"[信息] 摄像头IP: {camera_ip}")
        
        cap = self._try_connect(url)
        if not cap:
            print(f"[失败] 无法连接到摄像头: {url}")
            return
        
        last_capture_time = time.time()
        current_date = None
        camera_dir = None
        
        try:
            while self.is_running:
                # 持续读取帧，保持缓冲区清空，确保获取最新画面
                ret, frame = cap.read()
                
                if not ret or frame is None:
                    print(f"[警告] 摄像头 {camera_id} ({camera_ip}) 读取帧失败，尝试重连...")
                    cap.release()
                    cap = self._try_connect(url)
                    if not cap:
                        print(f"[错误] 摄像头 {camera_id} ({camera_ip}) 重连失败，停止捕获")
                        break
                    continue
                
                current_time = time.time()
                
                # 按设定间隔保存图像
                if current_time - last_capture_time >= self.capture_interval:
                    now = datetime.now()
                    date_str = now.strftime("%Y-%m-%d")
                    time_str = now.strftime("%H%M%S")
                    
                    # 如果日期变了，创建新的日期文件夹
                    if date_str != current_date:
                        current_date = date_str
                        # 文件夹结构: 根目录/日期/摄像头IP/
                        camera_dir = os.path.join(self.save_root_dir, date_str, camera_ip)
                        if not os.path.exists(camera_dir):
                            os.makedirs(camera_dir)
                            print(f"[信息] 创建目录: {camera_dir}")
                    
                    # 如果需要缩放
                    save_frame = frame
                    if self.resize_width > 0 and self.resize_height > 0:
                        save_frame = cv2.resize(frame, (self.resize_width, self.resize_height))
                    
                    # 文件名格式: IP_时间.jpg
                    filename = f"{camera_ip}_{time_str}.jpg"
                    filepath = os.path.join(camera_dir, filename)
                    
                    # 保存图像，使用JPEG压缩质量参数
                    cv2.imwrite(filepath, save_frame, [cv2.IMWRITE_JPEG_QUALITY, self.jpeg_quality])
                    
                    # 获取文件大小
                    file_size = os.path.getsize(filepath) / 1024  # KB
                    print(f"[保存] {date_str}/{camera_ip}/{filename} ({file_size:.1f}KB)")
                    
                    last_capture_time = current_time
                
                # 短暂休眠，避免CPU占用过高
                time.sleep(0.03)  # 约30fps的读取速度
        
        except Exception as e:
            print(f"[错误] 摄像头 {camera_id} ({camera_ip}) 捕获异常: {e}")
        finally:
            cap.release()
            print(f"[停止] 摄像头 {camera_id} ({camera_ip}) 已停止捕获")
    
    def start_capture(self):
        """开始捕获所有摄像头"""
        if self.is_running:
            print("[警告] 捕获已在运行中")
            return
        
        self.is_running = True
        print(f"[启动] 开始从 {len(self.camera_urls)} 个摄像头捕获图像")
        
        for i, url in enumerate(self.camera_urls):
            thread = threading.Thread(
                target=self._capture_from_camera,
                args=(i + 1, url),
                daemon=True
            )
            thread.start()
            self.capture_threads.append(thread)
        
        print("[信息] 所有捕获线程已启动")
    
    def stop_capture(self):
        """停止捕获"""
        print("[停止] 正在停止所有捕获线程...")
        self.is_running = False
        
        for thread in self.capture_threads:
            thread.join(timeout=2)
        
        self.capture_threads.clear()
        print("[完成] 所有捕获线程已停止")


def load_config(config_file="config.json"):
    """加载配置文件"""
    if os.path.exists(config_file):
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"[警告] 加载配置文件失败: {e}")
    return {}


def save_discovered_cameras(cameras, filename="discovered_cameras.json"):
    """保存发现的摄像头信息"""
    try:
        data = {
            "scan_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "cameras": [{"ip": ip, "ports": ports} for ip, ports in cameras]
        }
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"[保存] 摄像头信息已保存到: {filename}")
    except Exception as e:
        print(f"[错误] 保存摄像头信息失败: {e}")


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
                                   resize_height=resize_height)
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
                             resize_height=resize_height)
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
