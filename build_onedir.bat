@echo off
chcp 65001 >nul
echo ========================================
echo   摄像头捕获程序 - 文件夹打包脚本
echo ========================================
echo.

REM 激活conda环境
echo [1/4] 激活conda环境...
call conda activate camera
if %errorlevel% neq 0 (
    echo 错误：无法激活camera环境，请先创建环境
    pause
    exit /b 1
)

REM 安装PyInstaller（如果没有）
echo.
echo [2/4] 检查PyInstaller...
pip show pyinstaller >nul 2>&1
if %errorlevel% neq 0 (
    echo PyInstaller未安装，正在安装...
    pip install pyinstaller
)

REM 清理之前的构建
echo.
echo [3/4] 清理之前的构建...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist __pycache__ rmdir /s /q __pycache__

REM 执行打包
echo.
echo [4/4] 开始打包（文件夹模式）...
pyinstaller camera_onedir.spec

REM 检查打包结果
if %errorlevel% equ 0 (
    echo.
    echo ========================================
    echo   打包成功！
    echo ========================================
    echo.
    echo 生成的文件夹：
    echo   - dist\CameraCapture\
    echo.
    echo 文件夹内容：
    echo   - CameraCapture.exe （主程序）
    echo   - config.json （配置文件，可直接修改）
    echo   - _internal\ （依赖库）
    echo.
    echo 使用方式：
    echo   1. 进入 dist\CameraCapture\ 文件夹
    echo   2. 修改 config.json 配置摄像头
    echo   3. 双击运行 CameraCapture.exe
    echo.
    echo 分发方式：
    echo   将整个 dist\CameraCapture\ 文件夹打包成zip分发
    echo.
) else (
    echo.
    echo ========================================
    echo   打包失败！
    echo ========================================
    echo 请检查错误信息
)

pause
