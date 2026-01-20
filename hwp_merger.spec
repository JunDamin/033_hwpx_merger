# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['C:\\Users\\freed\\Documents\\python_projects\\033_hwpx_merger\\app\\main.py'],
    pathex=[],
    binaries=[],
    datas=[('C:\\Users\\freed\\Documents\\python_projects\\033_hwpx_merger\\assets', 'assets')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='hwp_merger',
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
    icon=['C:\\Users\\freed\\Documents\\python_projects\\033_hwpx_merger\\assets\\hwp_merger.ico'],
)
