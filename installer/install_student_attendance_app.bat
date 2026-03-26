@echo off
setlocal

set "INSTALL_DIR=%LocalAppData%\Programs\StudentAttendanceApp"
if not exist "%INSTALL_DIR%" mkdir "%INSTALL_DIR%"

copy /Y "StudentAttendanceApp.exe" "%INSTALL_DIR%\StudentAttendanceApp.exe" >nul

powershell -NoProfile -ExecutionPolicy Bypass -Command "$desktop = [Environment]::GetFolderPath('Desktop'); $shortcutPath = Join-Path $desktop 'Student Attendance App.lnk'; $shell = New-Object -ComObject WScript.Shell; $shortcut = $shell.CreateShortcut($shortcutPath); $shortcut.TargetPath = '%INSTALL_DIR%\StudentAttendanceApp.exe'; $shortcut.WorkingDirectory = '%INSTALL_DIR%'; $shortcut.Description = 'Open the Student Attendance App'; $shortcut.Save()"

echo Student Attendance App installed successfully.
echo Installed to: %INSTALL_DIR%
pause
