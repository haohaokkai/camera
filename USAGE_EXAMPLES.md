# 使用示例

## 场景1: 自动扫描并捕获

最简单的使用方式，程序会自动扫描网络：

```bash
python camera_capture.py
```

程序会：
1. 自动检测你的本地网络范围（如 192.168.1.0/24）
2. 扫描该网段所有IP地址
3. 查找开放常见摄像头端口的设备
4. 尝试连接并开始每秒捕获图像

## 场景2: 指定网络范围

如果你的摄像头在不同的网段，可以修改 `config.json`：

```json
{
  "network_range": "10.0.0.0/24"
}
```

## 场景3: 手动配置摄像头URL

如果你已知摄像头的连接信息：

### 海康威视摄像头示例

```json
{
  "camera_urls": [
    "rtsp://admin:12345@192.168.1.64:554/Streaming/Channels/1",
    "rtsp://admin:12345@192.168.1.65:554/Streaming/Channels/101"
  ]
}
```

### 大华摄像头示例

```json
{
  "camera_urls": [
    "rtsp://admin:admin123@192.168.1.100:554/cam/realmonitor?channel=1&subtype=0"
  ]
}
```

### 小米/萤石摄像头示例

```json
{
  "camera_urls": [
    "rtsp://admin:password@192.168.1.80:554/stream1"
  ]
}
```

### IP摄像头（Android应用）示例

```json
{
  "camera_urls": [
    "http://192.168.1.120:8080/video"
  ]
}
```

## 场景4: 多个不同品牌的摄像头

```json
{
  "camera_urls": [
    "rtsp://admin:hikpass@192.168.1.64:554/Streaming/Channels/1",
    "rtsp://admin:dahuapass@192.168.1.100:554/cam/realmonitor?channel=1&subtype=0",
    "rtsp://192.168.1.80:554/stream1",
    "http://192.168.1.120:8080/video"
  ],
  "save_dir": "all_cameras",
  "max_cameras": 20
}
```

## 场景5: 长时间运行

如果需要长时间运行（如监控系统），建议：

1. 定期清理图像文件
2. 或修改程序只保留最近N小时的图像

可以创建一个定时任务脚本 `cleanup.bat`：

```batch
@echo off
REM 删除7天前的图像
forfiles /p "captured_images" /s /m *.jpg /d -7 /c "cmd /c del @path"
```

## 场景6: 调试模式

如果连接失败，可以手动测试单个URL：

```python
import cv2

# 测试RTSP连接
url = "rtsp://admin:password@192.168.1.64:554/Streaming/Channels/1"
cap = cv2.VideoCapture(url)

if cap.isOpened():
    ret, frame = cap.read()
    if ret:
        print("成功！")
        cv2.imwrite("test.jpg", frame)
    else:
        print("无法读取帧")
else:
    print("无法打开摄像头")

cap.release()
```

## 常见摄像头RTSP路径

### 海康威视 (Hikvision)
```
rtsp://username:password@ip:554/Streaming/Channels/1
rtsp://username:password@ip:554/Streaming/Channels/101
rtsp://username:password@ip:554/h264/ch1/main/av_stream
```

### 大华 (Dahua)
```
rtsp://username:password@ip:554/cam/realmonitor?channel=1&subtype=0
rtsp://username:password@ip:554/cam/realmonitor?channel=1&subtype=1
```

### 萤石 (EZVIZ)
```
rtsp://admin:password@ip:554/h264/ch1/main/av_stream
rtsp://admin:password@ip:554/stream1
```

### TP-Link
```
rtsp://username:password@ip:554/stream1
rtsp://username:password@ip:554/stream2
```

### Axis
```
rtsp://username:password@ip:554/axis-media/media.amp
rtsp://username:password@ip:554/axis-media/media.amp?videocodec=h264
```

### Foscam
```
rtsp://username:password@ip:554/videoMain
rtsp://username:password@ip:554/videoSub
```

## 性能优化建议

### 1. 限制扫描范围
不要扫描整个B类网络（/16），应使用更小的范围：
```json
{
  "network_range": "192.168.1.0/24"  // 好
  // "network_range": "192.168.0.0/16"  // 太大，会很慢
}
```

### 2. 限制最大摄像头数量
```json
{
  "max_cameras": 5  // 根据你的CPU和网络能力调整
}
```

### 3. 调整捕获间隔
```json
{
  "capture_interval": 2.0  // 改为每2秒捕获一次
}
```

## 故障排除

### 问题1: 扫描很慢
- 减小网络范围
- 增加 `scan_timeout` 到 0.2 或更小

### 问题2: 连接超时
- 检查网络连通性: `ping 192.168.1.64`
- 检查端口开放: `telnet 192.168.1.64 554`
- 确认防火墙设置

### 问题3: 认证失败
- 确认用户名密码正确
- 某些摄像头有特殊字符需要URL编码
- 尝试通过浏览器或VLC先测试连接

### 问题4: 图像质量差
- 尝试主码流而非子码流
- 检查摄像头设置中的分辨率和码率配置

## 进阶用法

### 添加图像处理

可以修改 `_capture_from_camera` 方法添加图像处理：

```python
# 在保存前添加
import cv2
# 添加时间戳
timestamp_text = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
cv2.putText(frame, timestamp_text, (10, 30), 
            cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

# 或者降低分辨率节省空间
frame = cv2.resize(frame, (640, 480))

cv2.imwrite(filepath, frame)
```

### 集成到其他系统

程序可以作为模块导入：

```python
from camera_capture import CameraCapture

# 使用已知URL直接开始捕获
urls = ["rtsp://192.168.1.64:554/stream"]
capturer = CameraCapture(urls, save_dir="my_images")
capturer.start_capture()

# ... 做其他事情 ...

capturer.stop_capture()
```

---

**提示**: 请始终遵守隐私法规和道德规范，只访问你有权限的摄像头。
