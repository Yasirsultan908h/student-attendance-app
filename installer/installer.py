import shutil
import subprocess
import sys
from pathlib import Path
from tkinter import Tk, messagebox


APP_NAME = "StudentAttendanceApp.exe"


def source_exe():
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS) / APP_NAME
    return Path(__file__).with_name(APP_NAME)


def install_dir():
    return Path.home() / "AppData" / "Local" / "Programs" / "StudentAttendanceApp"


def create_desktop_shortcut(target_path):
    powershell_command = (
        "$desktop = [Environment]::GetFolderPath('Desktop'); "
        "$shortcutPath = Join-Path $desktop 'Student Attendance App.lnk'; "
        "$shell = New-Object -ComObject WScript.Shell; "
        "$shortcut = $shell.CreateShortcut($shortcutPath); "
        f"$shortcut.TargetPath = '{target_path}'; "
        f"$shortcut.WorkingDirectory = '{target_path.parent}'; "
        "$shortcut.Description = 'Open the Student Attendance App'; "
        "$shortcut.Save()"
    )
    subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", powershell_command],
        check=True,
    )


def main():
    root = Tk()
    root.withdraw()

    try:
        installer_source = source_exe()
        if not installer_source.exists():
            raise FileNotFoundError("Bundled application file was not found.")

        target_dir = install_dir()
        target_dir.mkdir(parents=True, exist_ok=True)
        target_path = target_dir / APP_NAME

        shutil.copy2(installer_source, target_path)
        create_desktop_shortcut(target_path)

        messagebox.showinfo(
            "Installation Complete",
            f"Student Attendance App was installed successfully.\n\nLocation:\n{target_path}",
        )
    except Exception as error:
        messagebox.showerror("Installation Failed", str(error))
        raise
    finally:
        root.destroy()


if __name__ == "__main__":
    main()
