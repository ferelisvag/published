@echo off
rem Builds dist\VeaglePCPulse.exe (needs Python 3 on Windows)
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" py -3 -m venv .venv || goto fail
".venv\Scripts\python.exe" -m pip install -q -r requirements.txt pyinstaller==6.22.3 || goto fail
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --onefile --console --name VeaglePCPulse --icon "%~dp0veagle-pc-pulse.ico" --add-data "%~dp0static;static" --add-data "%~dp0geo;geo" --hidden-import pystray._win32 --exclude-module PIL._avif --exclude-module PIL.AvifImagePlugin --distpath dist --workpath build --specpath build veagle_eye.py || goto fail
echo READY: dist\VeaglePCPulse.exe
exit /b 0
:fail
echo BUILD FAILED
exit /b 1
