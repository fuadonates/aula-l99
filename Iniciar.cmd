@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  python -m venv .venv || goto error
)
.venv\Scripts\python.exe -c "import mcp, rtmidi, webview, winrt.windows.devices.bluetooth" >nul 2>&1
if errorlevel 1 (
  .venv\Scripts\python.exe -m pip install -r requirements.txt || goto error
)
start "" .venv\Scripts\pythonw.exe botonera.py
if not errorlevel 1 exit /b
:error
pause
