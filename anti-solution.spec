# -*- mode: python ; coding: utf-8 -*-

import os


block_cipher = None

datas = []
if os.path.isdir("clamav_runtime"):
    datas.append(("clamav_runtime", "clamav"))
elif os.path.isdir("clamav"):
    datas.append(("clamav", "clamav"))


a = Analysis(
    ["anti-solution.py"],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=["PyQt5.sip"],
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
    [],
    exclude_binaries=True,
    name="anti-solution",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon="images/Gerald-G-Clam-Security-Guard-ico32x32.png",
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="anti-solution",
)
