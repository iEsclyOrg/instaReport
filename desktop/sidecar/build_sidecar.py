#!/usr/bin/env python3
"""Build the InstaReport Python sidecar (PyInstaller) for the current host or a
given Rust target triple, and drop it where Tauri expects an external binary.

Usage:
    python sidecar/build_sidecar.py                      # host triple
    python sidecar/build_sidecar.py --target aarch64-apple-darwin
    INSTAREPORT_ROOT=/path/to/engine python sidecar/build_sidecar.py

Steps:
  1. Resolve the engine root (INSTAREPORT_ROOT, else sibling layouts).
  2. pip install the engine requirements + PyInstaller.
  3. Download the Playwright Chromium build for this platform into sidecar/browsers.
  4. Run PyInstaller against sidecar-bridge.spec.
  5. Copy the frozen binary to src-tauri/binaries/sidecar-bridge-<triple>[.exe].

PyInstaller cannot cross-compile: run this on the OS/arch you are targeting
(e.g. macos-latest arm64 runners for aarch64-apple-darwin).
"""
from __future__ import annotations

import argparse
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

SIDECAR_DIR = Path(__file__).resolve().parent
APP_ROOT = SIDECAR_DIR.parent
BINARIES_DIR = APP_ROOT / "src-tauri" / "binaries"
BROWSERS_DIR = SIDECAR_DIR / "browsers"
DIST_BIN = SIDECAR_DIR / "dist" / "sidecar-bridge"


def resolve_engine_root() -> Path:
    env = os.environ.get("INSTAREPORT_ROOT")
    if env and (Path(env) / "instareport" / "__init__.py").is_file():
        return Path(env).resolve()
    for cand in (
        SIDECAR_DIR.parent / "instareport",
        APP_ROOT.parent / "InstaReport_v8.7.5",
        APP_ROOT.parent / "instareport-engine",
        APP_ROOT.parent / "engine",
    ):
        if (cand / "instareport" / "__init__.py").is_file():
            return cand.resolve()
    sys.exit(
        "Cannot locate the 'instareport' package. Set INSTAREPORT_ROOT to the "
        "folder that contains it (e.g. INSTAREPORT_ROOT=/path/to/InstaReport_v8.7.5)."
    )


def host_triple() -> str:
    system = platform.system().lower()
    machine = platform.machine().lower()
    if system == "windows":
        return "x86_64-pc-windows-msvc" if machine in ("amd64", "x86_64") else "aarch64-pc-windows-msvc"
    if system == "darwin":
        return "aarch64-apple-darwin" if machine in ("arm64", "aarch64") else "x86_64-apple-darwin"
    if system == "linux":
        return "x86_64-unknown-linux-gnu"
    sys.exit(f"Unsupported host platform: {system}/{machine}")


def run(cmd: list[str], **kwargs) -> None:
    print("+", " ".join(str(c) for c in cmd), flush=True)
    subprocess.run(cmd, check=True, **kwargs)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the InstaReport Python sidecar")
    parser.add_argument("--target", default=None, help="Rust target triple (default: host)")
    parser.add_argument("--skip-deps", action="store_true", help="Skip pip/playwright setup")
    args = parser.parse_args()

    triple = args.target or host_triple()
    engine_root = resolve_engine_root()
    print(f"engine root : {engine_root}")
    print(f"target      : {triple}")

    env = os.environ.copy()
    env["INSTAREPORT_ROOT"] = str(engine_root)
    env["PLAYWRIGHT_BROWSERS_PATH"] = str(BROWSERS_DIR)

    if not args.skip_deps:
        req = engine_root / "requirements.txt"
        if req.is_file():
            run([sys.executable, "-m", "pip", "install", "-r", str(req)])
        run([sys.executable, "-m", "pip", "install", "pyinstaller", "playwright"])
        BROWSERS_DIR.mkdir(parents=True, exist_ok=True)
        run([sys.executable, "-m", "playwright", "install", "chromium"], env=env)

    run(
        [sys.executable, "-m", "PyInstaller", "--clean", "--noconfirm", "sidecar-bridge.spec"],
        cwd=str(SIDECAR_DIR),
        env=env,
    )

    src = DIST_BIN.with_suffix(".exe") if platform.system().lower() == "windows" else DIST_BIN
    if not src.is_file():
        sys.exit(f"PyInstaller did not produce {src}")

    BINARIES_DIR.mkdir(parents=True, exist_ok=True)
    suffix = ".exe" if platform.system().lower() == "windows" else ""
    dest = BINARIES_DIR / f"sidecar-bridge-{triple}{suffix}"
    shutil.copy2(src, dest)
    print(f"sidecar     : {dest}")


if __name__ == "__main__":
    main()
