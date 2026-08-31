# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['C:/Users/국사학과/.gemini/antigravity/scratch/jiphyeonjeon/launcher.py'],
    pathex=[],
    binaries=[],
    datas=[('C:/Users/국사학과/.gemini/antigravity/scratch/jiphyeonjeon/app/static', 'app/static'), ('C:/Users/국사학과/.gemini/antigravity/scratch/jiphyeonjeon/app/templates', 'app/templates')],
    hiddenimports=['uvicorn.logging', 'uvicorn.loops', 'uvicorn.loops.auto', 'uvicorn.protocols', 'uvicorn.protocols.http', 'uvicorn.protocols.http.auto', 'uvicorn.protocols.websockets', 'uvicorn.protocols.websockets.auto', 'uvicorn.lifespans', 'uvicorn.lifespans.on', 'openpyxl', 'jinja2', 'websockets'],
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
    name='집현전_강의실관리시스템',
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
