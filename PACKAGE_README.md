# 摄像头捕获程序 - 打包快速指南

## 📦 已生成的打包文件

本项目已为您生成以下打包相关文件：

### Spec配置文件
- `camera_onefile.spec` - 单文件exe打包配置
- `camera_onedir.spec` - 文件夹形式打包配置

### 批处理脚本
- `build_onefile.bat` - 一键打包成单文件exe
- `build_onedir.bat` - 一键打包成文件夹

### 说明文档
- `BUILD_INSTRUCTIONS.md` - 详细打包说明
- `PACKAGE_README.md` - 本文件（快速指南）

---

## 🚀 快速打包（推荐新手）

### 方式一：单文件exe
双击运行 `build_onefile.bat`

**生成结果**：
```
release/
├── CameraCapture.exe  (约50-80MB)
└── config.json
```

**优点**：方便分发，只有一个exe文件  
**缺点**：每次修改config需要与exe放在一起

---

### 方式二：文件夹+exe（推荐）
双击运行 `build_onedir.bat`

**生成结果**：
```
dist/CameraCapture/
├── CameraCapture.exe
├── config.json         (可直接修改)
└── _internal/          (依赖库)
```

**优点**：config在文件夹内可直接修改  
**缺点**：文件较多

---

## 🛠️ 手动打包（高级用户）

### 前置步骤

```bash
# 1. 激活环境
conda activate camera

# 2. 安装PyInstaller
pip install pyinstaller
```

### 打包命令

**单文件模式**：
```bash
cd e:\work\package\dist\camera\camera
pyinstaller camera_onefile.spec
```

**文件夹模式**：
```bash
cd e:\work\package\dist\camera\camera
pyinstaller camera_onedir.spec
```

---

## 📋 打包前检查清单

在打包前，请确保：

- [x] ✅ 已创建camera conda环境
- [x] ✅ 已安装opencv-python和numpy
- [x] ✅ config.json配置正确
- [x] ✅ 程序在开发环境中能正常运行
- [x] ✅ 已安装PyInstaller

---

## 🔍 打包后测试

### 单文件版本测试

1. 进入 `release/` 文件夹
2. 确认 `CameraCapture.exe` 和 `config.json` 在同目录
3. 双击运行 `CameraCapture.exe`
4. 检查是否能正常连接摄像头并保存图像

### 文件夹版本测试

1. 进入 `dist/CameraCapture/` 文件夹
2. 修改 `config.json` 配置
3. 双击运行 `CameraCapture.exe`
4. 检查是否能正常工作
5. 尝试再次修改config，重启程序验证修改生效

---

## 📦 分发准备

### 单文件版本分发

```bash
# 压缩release文件夹
# 包含：
#   - CameraCapture.exe
#   - config.json
#   - README.txt (使用说明)
```

### 文件夹版本分发

```bash
# 压缩整个 dist/CameraCapture/ 文件夹
# 用户解压后直接可用
```

### 建议附带的文件

创建一个 `README.txt` 包含以下内容：

```
摄像头捕获程序使用说明
=======================

1. 配置摄像头
   打开 config.json，修改以下内容：
   - camera_urls: 摄像头RTSP地址
   - save_root_dir: 图片保存目录
   - capture_interval: 拍照间隔(秒)
   - jpeg_quality: 图片质量(1-100)

2. 运行程序
   双击 CameraCapture.exe

3. 停止程序
   在控制台窗口按 Ctrl+C

4. 技术支持
   [您的联系方式]
```

---

## ❗ 常见问题

### Q: 打包后运行报错

**A**: 检查以下几点：
1. config.json是否与exe在同目录（单文件模式）
2. 确认Windows系统已安装VC++ Redistributable
3. 尝试在命令行运行查看详细错误

### Q: 打包文件太大

**A**: 
1. 确保启用了UPX压缩 (`upx=True`)
2. 下载安装UPX: https://github.com/upx/upx/releases
3. 考虑排除更多不需要的库（修改spec文件的excludes）

### Q: 需要重新打包

**A**:
```bash
# 清理之前的构建
rmdir /s /q build dist

# 重新运行打包脚本
build_onedir.bat
```

### Q: 如何添加程序图标

**A**:
1. 准备一个 `.ico` 文件
2. 修改spec文件中的 `icon=None` 为 `icon='your_icon.ico'`
3. 重新打包

---

## 🎯 推荐配置

**日常使用推荐**：使用文件夹模式 (`build_onedir.bat`)
- ✅ 启动快
- ✅ 配置方便
- ✅ 易于维护

**外部分发推荐**：使用单文件模式 (`build_onefile.bat`)
- ✅ 只有一个exe
- ✅ 便于传输
- ✅ 看起来更专业

---

## 📞 技术支持

如遇到打包问题，请提供以下信息：
1. Python版本
2. PyInstaller版本
3. 完整的错误信息
4. 使用的spec文件

---

**最后更新**: 2025-11-24  
**PyInstaller版本**: >= 5.13.0  
**Python版本**: 3.10/3.11
