# -*- mode: python ; coding: utf-8 -*-


from PyInstaller.utils.hooks import collect_delvewheel_libs_directory
cam_data,cam_libs=collect_delvewheel_libs_directory('cv2_enumerate_cameras')

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=cam_libs,
    datas=cam_data+[('LICENSE-mistune.txt','.'),('LICENSE-camera.txt','.'),('face.onnx', '.'),('voices','voices'),('poses','poses'),('person.onnx','.'),('LICENSE-PPHumanSeg.txt','.'),('LICENSE-miniaudio.txt','.'),('moyu.ico','.'),('LICENSE-YuNet.txt','.')],
    hiddenimports=['_cffi_backend'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['torch', 'matplotlib', 'scipy', 'pandas', 'PyQt5'],
    noarchive=False,
    optimize=0,
)
# Camera input uses DirectShow / Media Foundation. No ffmpeg video-file reader.
a.binaries=[entry for entry in a.binaries if 'opencv_videoio_ffmpeg' not in entry[0].lower()]
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='别摸鱼啦',
    icon='moyu.ico',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
