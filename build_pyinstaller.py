import os
import sys
import subprocess
from pathlib import Path


def main() -> int:
    root = Path(__file__).resolve().parent
    entrypoint = root / "app" / "main.py"
    icon_path = root / "assets" / "hwp_merger.ico"

    if not entrypoint.is_file():
        print(f"Entrypoint not found: {entrypoint}")
        return 1

    if not icon_path.is_file():
        print(f"Icon not found: {icon_path}")
        return 1

    data_spec = f"{root / 'assets'}{os.pathsep}assets"

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--windowed",
        "--name",
        "hwp_merger",
        "--icon",
        str(icon_path),
        "--add-data",
        data_spec,
        str(entrypoint),
    ]

    print("Running:", " ".join(cmd))
    return subprocess.call(cmd)


if __name__ == "__main__":
    raise SystemExit(main())
