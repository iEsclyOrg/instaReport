# -*- mode: python ; coding: utf-8 -*-
import os

from PyInstaller.utils.hooks import collect_data_files, collect_submodules


# Resolve the engine root — the folder that contains the `instareport` package.
# Override with INSTAREPORT_ROOT; otherwise probe the usual sibling layouts so
# the spec is portable across dev machines, CI checkouts and Windows/macOS/Linux.
def _resolve_engine_root():
    env = os.environ.get("INSTAREPORT_ROOT")
    if env and os.path.isdir(os.path.join(env, "instareport")):
        return os.path.abspath(env)
    here = os.path.abspath(SPECPATH)
    for cand in (
        os.path.join(here, "..", "instareport"),
        os.path.join(here, "..", "..", "InstaReport_v8.7.5"),
        os.path.join(here, "..", "..", "instareport-engine"),
        os.path.join(here, "..", "..", "engine"),
    ):
        cand = os.path.abspath(cand)
        if os.path.isfile(os.path.join(cand, "instareport", "__init__.py")):
            return cand
    raise SystemExit(
        "sidecar-bridge.spec: cannot locate the 'instareport' package. "
        "Set INSTAREPORT_ROOT to the folder that contains it."
    )


ENGINE_ROOT = _resolve_engine_root()

# Bundle the whole engine package: static `pathex` analysis only follows the
# imports reachable at build time, while the engine pulls modules in lazily.
datas = []
datas += collect_data_files("playwright_stealth")
datas += collect_data_files("instareport", include_py_files=True)

hiddenimports = collect_submodules("instareport")

a = Analysis(
    ["sidecar_bridge.py"],
    pathex=[ENGINE_ROOT],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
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
    name="sidecar-bridge",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=os.environ.get("PYINSTALLER_TARGET_ARCH") or None,
    codesign_identity=None,
    entitlements_file=None,
)
