# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec file for Camera Streamer
# Run this from the project root: pyinstaller packaging/CameraStreamer.spec

import os

# Get the project root directory (parent of this spec file's directory)
spec_dir = os.path.dirname(os.path.abspath(SPEC))
project_root = os.path.dirname(spec_dir)

block_cipher = None

a = Analysis(
    [os.path.join(project_root, 'camera_control_panel.py')],
    pathex=[],
    binaries=[],
    datas=[
        (os.path.join(project_root, 'yolov8n.pt'), '.'),
    ],
    hiddenimports=[
        'cv2',
        'numpy',
        'ultralytics',
        'PIL',
        'PIL._tkinter_finder',
        'tkinter',
        'email_notifier',
        'camera_stream',
        'person_detector',
        'person_recorder',
        'person_cup_detector',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='CameraStreamer',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # Set to True if you want to see console output for debugging
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,  # Add path to .ico file if you have one
)

