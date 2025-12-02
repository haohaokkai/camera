# 摄像头捕获程序打包说明

## 环境准备

### 1. 安装PyInstaller

```bash
# 激活conda环境
conda activate camera

# 安装PyInstaller
pip install pyinstaller

# 验证安装
pyinstaller --version
```

### 2. 可选：安装UPX（用于压缩exe）

下载地址：https://github.com/upx/upx/releases
解压后将upx.exe放到系统PATH目录中

---

## 打包方式

### 方式一：单文件exe（推荐用于分发）

**优点**：
- ✅ 只有一个exe文件，方便分发
- ✅ 文件体积较小（~50-80MB）
- ✅ 启动速度稍慢（需要解压到临时目录）

**缺点**：
- ❌ config.json需要与exe放在同目录
- ❌ 每次启动需要解压（首次启动较慢）

**打包命令**：
```bash
cd e:\work\package\dist\camera\camera
pyinstaller camera_onefile.spec
```

**生成位置**：
- `dist/CameraCapture.exe` - 可执行文件
- 需要手动将 `config.json` 复制到exe同目录

**使用方式**：
```
CameraCapture/
├── CameraCapture.exe
└── config.json  (手动复制)
```

---

### 方式二：文件夹+exe（推荐用于开发和维护）

**优点**：
- ✅ config.json直接在文件夹内，方便修改
- ✅ 启动速度快
- ✅ 所有依赖文件清晰可见

**缺点**：
- ❌ 文件较多，不便分发
- ❌ 总体积稍大（~100-150MB）

**打包命令**：
```bash
cd e:\work\package\dist\camera\camera
pyinstaller camera_onedir.spec
```

**生成位置**：
- `dist/CameraCapture/` - 应用程序文件夹

**文件结构**：
```
CameraCapture/
├── CameraCapture.exe    - 主程序
├── config.json          - 配置文件（可直接修改）
├── _internal/           - 依赖库和资源
│   ├── cv2/
│   ├── numpy/
│   └── ...
```

**使用方式**：
- 直接运行 `CameraCapture.exe`
- 需要修改配置时，直接编辑同目录的 `config.json`

---

## 完整打包流程示例

### 打包单文件版本

```bash
# 1. 激活环境
conda activate camera

# 2. 进入项目目录
cd e:\work\package\dist\camera\camera

# 3. 执行打包
pyinstaller camera_onefile.spec

# 4. 清理并准备发布
mkdir release
copy dist\CameraCapture.exe release\
copy config.json release\

# 5. 发布目录：release/
```

### 打包文件夹版本

```bash
# 1. 激活环境
conda activate camera

# 2. 进入项目目录
cd e:\work\package\dist\camera\camera

# 3. 执行打包
pyinstaller camera_onedir.spec

# 4. 发布目录：dist/CameraCapture/
# 可以直接将整个文件夹压缩分发
```

---

## 高级配置

### 添加程序图标

1. 准备一个 `.ico` 文件（如 `camera.ico`）
2. 修改spec文件中的 `icon=None` 为：
   ```python
   icon='camera.ico'
   ```

### 隐藏控制台窗口（不推荐）

如果不需要看到日志输出，可以修改spec文件：
```python
console=False,  # 改为False
```

**注意**：隐藏控制台后，所有print输出都看不到，不利于调试问题。

### 减小文件体积

在spec文件的 `excludes` 列表中添加不需要的库：
```python
excludes=[
    'matplotlib',
    'PIL',
    'tkinter',
    'pandas',
    'scipy',
    'IPython',
    'jupyter',
],
```

---

## 常见问题

### Q1: 打包后运行报错找不到config.json

**单文件模式**：
- 确保 `config.json` 与 `CameraCapture.exe` 在同一目录

**文件夹模式**：
- config.json应该已经自动包含在内
- 检查 `dist/CameraCapture/` 下是否有 `config.json`

### Q2: 打包后运行报错缺少cv2模块

尝试在spec文件中添加更多隐藏导入：
```python
hiddenimports=[
    'cv2',
    'cv2.cv2',
    'numpy',
    'numpy.core',
    # ...
],
```

### Q3: 打包文件太大

- 启用UPX压缩：确保 `upx=True`
- 排除不需要的模块：扩充 `excludes` 列表
- 使用单文件模式而非文件夹模式

### Q4: 需要重新打包怎么办

```bash
# 清理之前的构建
rmdir /s /q build dist

# 重新打包
pyinstaller camera_onedir.spec
```

---

## 推荐配置

**建议使用文件夹模式 (camera_onedir.spec)**，原因：
1. ✅ config.json在文件夹内可直接修改
2. ✅ 启动速度快
3. ✅ 依赖清晰，便于排查问题
4. ✅ 适合长期维护

**分发方式**：
- 将 `dist/CameraCapture/` 整个文件夹压缩成zip
- 用户解压后直接运行即可
- 用户可以随时修改config.json配置

---

## 打包后的程序使用说明

### 配置摄像头

编辑 `config.json`：
```json
{
  "camera_urls": [
    "rtsp://admin:@192.168.10.111:554/",
    "rtsp://admin:@192.168.10.112:554/"
  ],
  "save_root_dir": "E:/camera_img",
  "capture_interval": 2.0,
  "jpeg_quality": 90
}
```

### 运行程序

双击 `CameraCapture.exe` 即可启动

### 停止程序

在控制台窗口按 `Ctrl+C`

---

**打包完成后，记得测试以下功能**：
- ✅ 程序能正常启动
- ✅ 能读取config.json配置
- ✅ 能连接摄像头
- ✅ 能正常保存图像
- ✅ 修改config.json后重启生效

**打包日期**: 2025-11-24  
**PyInstaller版本**: 建议 >= 5.13.0
