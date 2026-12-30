# -*- mode: python ; coding: utf-8 -*-
#
# filely.spec — PyInstaller build configuration for Filely
#
# To rebuild the .exe at any time, run from the project root:
#   pyinstaller filely.spec
#
# Output: dist/Filely.exe  (single-file executable, no installer needed)

import os
from PyInstaller.utils.hooks import collect_data_files

block_cipher = None

# ---------------------------------------------------------------------------
# Data files to bundle into the .exe
# Each tuple is (source_glob_or_dir, destination_folder_inside_bundle)
# ---------------------------------------------------------------------------
added_files = [
    # The three web UI files — served from STATIC_DIR at runtime.
    # They land at web/static/ inside sys._MEIPASS, matching the STATIC_DIR
    # path we set in web/server.py.
    (os.path.join("web", "static", "index.html"),  os.path.join("web", "static")),
    (os.path.join("web", "static", "styles.css"),  os.path.join("web", "static")),
    (os.path.join("web", "static", "app.js"),       os.path.join("web", "static")),
]

a = Analysis(
    ["main.py"],                   # Entry point
    pathex=["."],                  # Project root on the search path
    binaries=[],
    datas=added_files,
    hiddenimports=[
        # tkinter is used by _pick_folder_dialog; PyInstaller may miss it
        # on some Python distributions.
        "tkinter",
        "tkinter.filedialog",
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
    name="Filely",                 # Output filename: Filely.exe
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,                      # Compress the binary if UPX is available
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,                  # Keep a console window so users see startup messages
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    onefile=True,                  # Single .exe — no folder of files to distribute
)
