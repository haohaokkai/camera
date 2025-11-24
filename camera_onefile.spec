# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec file for Camera Capture - One File Mode
# 打包成单个exe文件，config.json需要与exe同目录

block_cipher = None

a = Analysis(
    ['camera_capture.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('config.json', '.'),  # 将config.json复制到exe同目录
    ],
    hiddenimports=[
        'cv2',
        'numpy',
        'queue',
        'concurrent.futures',
        'threading',
        'urllib.parse',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'matplotlib',
        'PIL',
        'tkinter',
        'pandas',
        'scipy',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(
    a.pure,
    a.zipped_data,
    cipher=block_cipher,
)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='CameraCapture',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,  # 使用UPX压缩（需要安装UPX）
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,  # 显示控制台窗口
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,  # 可以添加图标文件路径
)
