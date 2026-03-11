"""
Сборка desktop-приложения competitionmonitor.exe через PyInstaller.
Запуск из корня проекта: python desktop/build.py
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DESKTOP = ROOT / "desktop"
NAME = "competitionmonitor"
ENTRY = "ui_main.py"


def main():
    # PyInstaller: один файл, консоль отключена для GUI
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--name", NAME,
        "--onefile",
        "--windowed",
        "--clean",
        "--noconfirm",
        # Ищем модули в корне проекта
        "--paths", str(ROOT),
        str(DESKTOP / ENTRY),
    ]
    print("Running:", " ".join(cmd))
    subprocess.run(cmd, cwd=str(ROOT))
    dist_exe = ROOT / "dist" / f"{NAME}.exe"
    if dist_exe.exists():
        print("Сборка завершена:", dist_exe)
    else:
        print("Ожидаемый файл не найден:", dist_exe)


if __name__ == "__main__":
    main()
