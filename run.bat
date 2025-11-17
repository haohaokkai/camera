@echo off
chcp 65001 >nul
echo ====================================
echo 网络摄像头扫描和图像捕获系统
echo ====================================
echo.

REM 检查Python是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未检测到Python，请先安装Python 3.7+
    pause
    exit /b 1
)

REM 检查依赖是否安装
echo [检查] 正在检查依赖...
python -c "import cv2" >nul 2>&1
if errorlevel 1 (
    echo [警告] OpenCV未安装，正在安装依赖...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo [错误] 依赖安装失败
        pause
        exit /b 1
    )
)

echo [启动] 开始运行程序...
echo.
python camera_capture.py

pause
