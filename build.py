"""Build a standalone executable of the app using PyInstaller.

Run this on the OS you want the executable for — PyInstaller cannot
cross-compile. Output lands in `dist/` next to this script:

  Windows:  dist/KSPTouristMissionViewer.exe
  macOS:    dist/KSPTouristMissionViewer.app  (and a plain binary alongside)
  Linux:    dist/KSPTouristMissionViewer

Usage:
    pip install -r requirements.txt
    pip install pyinstaller
    python build.py
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

APP_NAME = "KSPTouristMissionViewer"
ENTRY_POINT = "app.py"

# Everything we want PyInstaller to produce ends up in these folders; we wipe
# them first so stale artifacts from an earlier build can't be picked up.
BUILD_DIRS = ("build", "dist")
SPEC_FILE = f"{APP_NAME}.spec"


def main() -> int:
    project_root = Path(__file__).resolve().parent

    # Fail fast if PyInstaller isn't available. A clear message here saves
    # the user from decoding a cryptic ImportError later.
    try:
        import PyInstaller  # noqa: F401
    except ImportError:
        print("PyInstaller is not installed. Run:  pip install pyinstaller")
        return 1

    _clean(project_root)

    args = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",              # overwrite dist/ without prompting
        "--clean",                  # clear PyInstaller's own cache
        "--onefile",                # single-file executable
        "--windowed",               # no console window (GUI app)
        "--name", APP_NAME,
        # Ensure Qt/openpyxl submodules are collected. PyInstaller's static
        # analysis finds most imports, but these flags are insurance against
        # dynamically-imported plugins being missed.
        "--collect-submodules", "PySide6",
        "--collect-submodules", "openpyxl",
        ENTRY_POINT,
    ]

    print("Running:", " ".join(args))
    result = subprocess.run(args, cwd=project_root)
    if result.returncode != 0:
        print("\nPyInstaller build failed.")
        return result.returncode

    _report_output(project_root)
    return 0


def _clean(root: Path) -> None:
    """Remove previous build artifacts so the new build is reproducible."""
    for name in BUILD_DIRS:
        path = root / name
        if path.exists():
            shutil.rmtree(path)
    spec = root / SPEC_FILE
    if spec.exists():
        spec.unlink()


def _report_output(root: Path) -> None:
    dist = root / "dist"
    print("\nBuild complete. Artifacts in", dist)
    for item in sorted(dist.iterdir()):
        size_mb = item.stat().st_size / (1024 * 1024)
        print(f"  {item.name}  ({size_mb:.1f} MB)")


if __name__ == "__main__":
    sys.exit(main())
