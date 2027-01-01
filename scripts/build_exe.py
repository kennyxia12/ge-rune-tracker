"""Builds dist/RuneTracker.zip. Usage: python scripts/build_exe.py 0.2.1

The zip holds a folder with RuneTracker.exe and the files it needs. A single .exe would be
handier, but it has to unpack itself when it runs, and Windows Defender flagged one.
"""

import re
import shutil
import sys
from pathlib import Path

import PyInstaller.__main__

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "src" / "rune_tracker"
BUILD = ROOT / "build"
DIST = ROOT / "dist"

# Shown under Properties > Details in Windows. Antivirus tools also distrust files without it.
VERSION_INFO = """\
VSVersionInfo(
    ffi=FixedFileInfo(filevers={numbers}, prodvers={numbers}),
    kids=[
        StringFileInfo([StringTable("040904B0", [
            StringStruct("CompanyName", "kennyxia12"),
            StringStruct("FileDescription", "Rune Tracker overlay for Path of Exile 2"),
            StringStruct("FileVersion", "{version}"),
            StringStruct("InternalName", "RuneTracker"),
            StringStruct("LegalCopyright", "Copyright (c) 2026 kennyxia12. MIT License."),
            StringStruct("OriginalFilename", "RuneTracker.exe"),
            StringStruct("ProductName", "Rune Tracker"),
            StringStruct("ProductVersion", "{version}"),
        ])]),
        VarFileInfo([VarStruct("Translation", [1033, 1200])]),
    ],
)
"""


def main() -> None:
    version = sys.argv[1] if len(sys.argv) == 2 else ""
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        sys.exit("Give a version such as 0.2.1")

    BUILD.mkdir(exist_ok=True)
    version_file = BUILD / "version_info.txt"
    numbers = (*map(int, version.split(".")), 0)  # Windows wants four numbers.
    version_file.write_text(VERSION_INFO.format(numbers=numbers, version=version), encoding="utf-8")

    PyInstaller.__main__.run(
        [
            str(PACKAGE / "__main__.py"),
            "--noconfirm",
            "--onedir",
            "--windowed",
            "--name=RuneTracker",
            f"--icon={PACKAGE / 'data' / 'icon.ico'}",
            f"--version-file={version_file}",
            f"--paths={PACKAGE.parent}",
            f"--add-data={PACKAGE / 'data'}:rune_tracker/data",
            f"--specpath={BUILD}",
            f"--workpath={BUILD}",
            f"--distpath={DIST}",
        ]
    )
    shutil.make_archive(str(DIST / "RuneTracker"), "zip", DIST, "RuneTracker")


if __name__ == "__main__":
    main()
