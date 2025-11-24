# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec file for Camera Capture - One Directory Mode
# 打包成文件夹形式，config.json在文件夹内可修改

block_cipher = None

a = Analysis(
    ['camera_capture.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('config.json', '.'),  # 将config.json复制到应用文件夹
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
    [],
    exclude_binaries=True,  # 不将二进制文件打包到exe中
    name='CameraCapture',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,  # 显示控制台窗口
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,  # 可以添加图标文件路径
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='CameraCapture',  # 生成的文件夹名称
)
