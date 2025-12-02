@echo off
chcp 65001 >nul
echo ========================================
echo   摄像头捕获程序 - 单文件打包脚本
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
echo [4/4] 开始打包（单文件模式）...
pyinstaller camera_onefile.spec

REM 创建发布目录
if %errorlevel% equ 0 (
    echo.
    echo ========================================
    echo   打包成功！
    echo ========================================
    echo.
    echo 生成的文件：
    echo   - dist\CameraCapture.exe
    echo.
    echo 下一步操作：
    echo   1. 将 config.json 复制到 exe 同目录
    echo   2. 双击运行 CameraCapture.exe
    echo.
    
    REM 自动创建release目录并复制文件
    if not exist release mkdir release
    copy dist\CameraCapture.exe release\ >nul
    copy config.json release\ >nul
    echo 已自动创建 release 文件夹并复制必要文件
    echo.
) else (
    echo.
    echo ========================================
    echo   打包失败！
    echo ========================================
    echo 请检查错误信息
)

pause
