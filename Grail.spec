# -*- mode: python ; coding: utf-8 -*-
# PyInstaller build:  pyinstaller --noconfirm Grail.spec
# Produces a single windowed executable in dist/ (Grail.exe on Windows, Grail on Linux).
import re
import sys

with open("version.py", encoding="utf-8") as f:
    VERSION = re.search(r'__version__\s*=\s*"([^"]+)"', f.read()).group(1)

IS_WINDOWS = sys.platform.startswith("win")

version_info = None
if IS_WINDOWS:
    from PyInstaller.utils.win32.versioninfo import (
        VSVersionInfo, FixedFileInfo, StringFileInfo, StringTable, StringStruct, VarFileInfo, VarStruct)
    nums = tuple(int(n) for n in re.findall(r"\d+", VERSION)[:3]) + (0,)
    version_info = VSVersionInfo(
        ffi=FixedFileInfo(filevers=nums, prodvers=nums),
        kids=[
            StringFileInfo([StringTable("040904B0", [
                StringStruct("FileDescription", "Grail - HoMM3 Trainer"),
                StringStruct("ProductName", "Grail"),
                StringStruct("FileVersion", VERSION),
                StringStruct("ProductVersion", VERSION),
                StringStruct("OriginalFilename", "Grail.exe"),
            ])]),
            VarFileInfo([VarStruct("Translation", [1033, 1200])]),
        ],
    )

a = Analysis(
    ["homm3_gui.py"],
    pathex=[],
    datas=[("presets.json", "."), ("assets/icon.png", "assets")],
    hiddenimports=[],
    excludes=["PIL", "numpy", "unittest", "pydoc", "test"],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="Grail",
    console=False,
    upx=False,  # UPX-packed executables trip antivirus heuristics far more often
    icon="assets/icon.ico" if IS_WINDOWS else None,
    version=version_info,
)
