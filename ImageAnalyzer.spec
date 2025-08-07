# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['MedSekhmet_main.py'],
    pathex=[],
    binaries=[],
    datas=[('C:\\Users\\Medapp\\.conda\\envs\\OCT2\\Lib/site-packages/matplotlib/mpl-data', 'matplotlib/mpl-data')],
    hiddenimports=['numpy', 'PIL', 'pydicom', 'matplotlib', 'PyQt5'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['PySide6', 'PySide2', 'PyQt6'],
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
    name='ImageAnalyzer',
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
