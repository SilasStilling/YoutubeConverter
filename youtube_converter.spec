# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller build config for YouTube Converter.

Produces a onedir, windowed bundle in dist/YouTube Converter/, with
customtkinter assets collected and ffmpeg/ffprobe bundled so the installed
app needs nothing on the end user's machine.

Build:  pyinstaller youtube_converter.spec   (or run build.ps1)
"""

import os

from PyInstaller.utils.hooks import collect_all

ROOT = SPECPATH  # directory containing this spec (injected by PyInstaller)
APP_NAME = "YouTube Converter"


FFMPEG_STAGE = os.path.join(ROOT, "build_tools", "ffmpeg")


def _staged(exe):
    path = os.path.join(FFMPEG_STAGE, exe)
    if not os.path.exists(path):
        raise SystemExit(
            f"ERROR: {exe} not found in build_tools\\ffmpeg. Run build.ps1 "
            f"(it downloads a slim 'essentials' ffmpeg into that folder), or "
            f"place ffmpeg.exe and ffprobe.exe there manually."
        )
    return path


# Use the slim ffmpeg staged by build.ps1, not whatever full build is on PATH.
ffmpeg_path = _staged("ffmpeg.exe")
ffprobe_path = _staged("ffprobe.exe")

# customtkinter ships theme JSON + fonts that must be collected, or the
# frozen app crashes on startup.
ctk_datas, ctk_binaries, ctk_hiddenimports = collect_all("customtkinter")

datas = ctk_datas + [
    (ffmpeg_path, "."),
    (ffprobe_path, "."),
]

a = Analysis(
    [os.path.join(ROOT, "main.py")],
    pathex=[ROOT],
    binaries=ctk_binaries,
    datas=datas,
    hiddenimports=ctk_hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name=APP_NAME,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    icon=os.path.join(ROOT, "assets", "app.ico"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name=APP_NAME,
)
